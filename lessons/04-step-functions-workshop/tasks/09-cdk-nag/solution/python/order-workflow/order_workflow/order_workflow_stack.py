from aws_cdk import Acknowledgment, CfnOutput, Duration, RemovalPolicy, Stack, Validations
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subscriptions
from aws_cdk import aws_stepfunctions as sfn
from aws_cdk import aws_stepfunctions_tasks as tasks
from constructs import Construct


class OrderWorkflowStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Every order, keyed on its id
        table = dynamodb.TableV2(
            self,
            "OrdersTable",
            partition_key=dynamodb.Attribute(name="orderId", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # The function's own log group, and a role that can only write there
        stock_logs = logs.LogGroup(
            self,
            "CheckStockLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        stock_role = iam.Role(self, "CheckStockRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        stock_logs.grant_write(stock_role)

        # The stock service the workflow calls for each item
        check_stock_function = lambda_.Function(
            self,
            "CheckStockFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="check_stock.handler",
            code=lambda_.Code.from_asset("functions"),
            role=stock_role,
            log_group=stock_logs,
        )
        Validations.of(check_stock_function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )

        # 1. Keep what the workflow needs in variables, then save the order
        receive_order = sfn.Pass.jsonata(
            self,
            "ReceiveOrder",
            assign={
                "orderId": "{% $states.input.orderId %}",
                "items": "{% $states.input.items %}",
                "total": "{% $sum($states.input.items.(price * quantity)) %}",
            },
        )
        save_order = tasks.DynamoPutItem.jsonata(
            self,
            "SaveOrder",
            table=table,
            item={
                "orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}"),
                "status": tasks.DynamoAttributeValue.from_string("RECEIVED"),
                "total": tasks.DynamoAttributeValue.number_from_string("{% $string($total) %}"),
            },
        )

        # 2. Check the stock of each item, retrying when the stock service is down
        check_item = tasks.LambdaInvoke.jsonata(
            self,
            "CheckItem",
            lambda_function=check_stock_function,
            outputs="{% $states.result.Payload %}",
        )
        check_item.add_retry(
            errors=["StockServiceUnavailable"],
            interval=Duration.seconds(1),
            max_attempts=3,
            backoff_rate=2,
            jitter_strategy=sfn.JitterType.FULL,
        )
        check_stock = sfn.Map.jsonata(
            self,
            "CheckStock",
            items=sfn.ProvideItems.jsonata("{% $items %}"),
            max_concurrency=5,
        )
        check_stock.item_processor(check_item)

        # Finish an order: approved or rejected, with the reason
        # Approve an order: record it and announce it, at the same time
        record_approval = tasks.DynamoUpdateItem.jsonata(
            self,
            "RecordApproval",
            table=table,
            key={"orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}")},
            update_expression="SET #status = :status",
            expression_attribute_names={"#status": "status"},
            expression_attribute_values={":status": tasks.DynamoAttributeValue.from_string("APPROVED")},
        )
        announce_approval = tasks.EventBridgePutEvents.jsonata(
            self,
            "AnnounceApproval",
            entries=[
                tasks.EventBridgePutEventsEntry(
                    source="order-workflow",
                    detail_type="OrderApproved",
                    detail=sfn.TaskInput.from_object({"orderId": "{% $orderId %}", "total": "{% $total %}"}),
                )
            ],
        )
        approve_order = sfn.Parallel.jsonata(
            self,
            "ApproveOrder",
            outputs={"orderId": "{% $orderId %}", "status": "APPROVED"},
        )
        approve_order.branch(record_approval).branch(announce_approval)
        reject_order = tasks.DynamoUpdateItem.jsonata(
            self,
            "RejectOrder",
            table=table,
            key={"orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}")},
            update_expression="SET #status = :status, #reason = :reason",
            expression_attribute_names={"#status": "status", "#reason": "reason"},
            expression_attribute_values={
                ":status": tasks.DynamoAttributeValue.from_string("REJECTED"),
                ":reason": tasks.DynamoAttributeValue.from_string("{% $reason %}"),
            },
            outputs={"orderId": "{% $orderId %}", "status": "REJECTED", "reason": "{% $reason %}"},
        )
        order_failed = sfn.Fail.jsonata(
            self,
            "OrderFailed",
            error="OrderFailed",
            cause="The stock service didn't answer, even after three retries.",
        )
        check_stock.add_catch(reject_order, errors=["OutOfStock"], assign={"reason": "OutOfStock"})
        check_stock.add_catch(order_failed, errors=["States.ALL"])

        # 3. Big orders wait for a person to approve them
        topic = sns.Topic(self, "ApprovalTopic", enforce_ssl=True)
        approver_email = self.node.try_get_context("approverEmail")
        if approver_email:
            topic.add_subscription(subscriptions.EmailSubscription(approver_email))

        wait_for_approval = tasks.SnsPublish.jsonata(
            self,
            "WaitForApproval",
            topic=topic,
            integration_pattern=sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
            subject="An order needs your approval",
            message=sfn.TaskInput.from_text(
                "{% 'Order ' & $orderId & ' comes to ' & $string($total)"
                " & '. Task token: ' & $states.context.Task.Token %}"
            ),
            task_timeout=sfn.Timeout.duration(Duration.hours(1)),
        )
        wait_for_approval.add_catch(reject_order, errors=["States.Timeout"], assign={"reason": "NoAnswer"})

        is_approved = (
            sfn.Choice.jsonata(self, "IsApproved", assign={"reason": "NotApproved"})
            .when(sfn.Condition.jsonata("{% $states.input.approved = true %}"), approve_order)
            .otherwise(reject_order)
        )
        needs_approval = (
            sfn.Choice.jsonata(self, "NeedsApproval")
            .when(sfn.Condition.jsonata("{% $total > 100 %}"), wait_for_approval.next(is_approved))
            .otherwise(approve_order)
        )

        # The state machine, with every state written in JSONata
        workflow_logs = logs.LogGroup(
            self,
            "OrderWorkflowLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        state_machine = sfn.StateMachine(
            self,
            "OrderWorkflow",
            definition_body=sfn.DefinitionBody.from_chainable(
                receive_order.next(save_order).next(check_stock).next(needs_approval)
            ),
            query_language=sfn.QueryLanguage.JSONATA,
            tracing_enabled=True,
            logs=sfn.LogOptions(destination=workflow_logs, level=sfn.LogLevel.ALL, include_execution_data=True),
        )

        Validations.of(state_machine.role).acknowledge(
            Acknowledgment(
                id="AwsSolutions-IAM5[Resource::*]",
                reason="X-Ray tracing and CloudWatch Logs delivery actions don't support resource-level permissions.",
            )
        )
        Validations.of(state_machine.role).acknowledge(
            Acknowledgment(
                id="AwsSolutions-IAM5[Resource::<CheckStockFunction65E363F2.Arn>:*]",
                reason="Lets the workflow invoke the stock function's versions and aliases; it's still one function.",
            )
        )

        CfnOutput(self, "StateMachineArn", value=state_machine.state_machine_arn)
        CfnOutput(self, "TableName", value=table.table_name)
