from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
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

        # The stock service the workflow calls for each item
        check_stock_function = lambda_.Function(
            self,
            "CheckStockFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="check_stock.handler",
            code=lambda_.Code.from_asset("functions"),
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

        # The state machine, with every state written in JSONata
        state_machine = sfn.StateMachine(
            self,
            "OrderWorkflow",
            definition_body=sfn.DefinitionBody.from_chainable(receive_order.next(save_order)),
            query_language=sfn.QueryLanguage.JSONATA,
        )

        CfnOutput(self, "StateMachineArn", value=state_machine.state_machine_arn)
        CfnOutput(self, "TableName", value=table.table_name)
