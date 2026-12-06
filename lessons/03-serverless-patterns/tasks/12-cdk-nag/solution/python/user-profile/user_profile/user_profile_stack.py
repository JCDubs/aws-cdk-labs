import json

from aws_cdk import Acknowledgment, Aws, CfnOutput, Duration, RemovalPolicy, Stack, Validations
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_lambda_destinations as destinations
from aws_cdk import aws_logs as logs
from aws_cdk.aws_apigatewayv2_integrations import HttpEventBridgeIntegration, HttpSqsIntegration
from constructs import Construct

from user_profile.failure_queue import FailureQueue
from user_profile.queue_processor import QueueProcessor


class UserProfileStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # One table for every user's addresses and favourites
        self.table = dynamodb.TableV2(
            self,
            "ProfileTable",
            partition_key=dynamodb.Attribute(name="userId", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="itemId", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Powertools for AWS Lambda, from the Lambda layer AWS publishes in every Region
        self.powertools = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "Powertools",
            f"arn:aws:lambda:{Aws.REGION}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python314-x86_64:44",
        )

        # Favourites: the API puts each request on a queue, and a function saves them in batches
        favourites_function = self.new_function("FavouritesFunction", "favourites.handler")
        favourites = QueueProcessor(self, "Favourites", handler=favourites_function, max_receive_count=3)

        # Addresses: the API puts each request on an event bus, and a rule sends it to a function
        bus = events.EventBus(self, "ProfileBus")
        failed_addresses = FailureQueue(self, "FailedAddresses")
        addresses_function = self.new_function(
            "AddressesFunction",
            "addresses.handler",
            retry_attempts=2,
            on_failure=destinations.SqsDestination(failed_addresses.queue),
        )
        events.Rule(
            self,
            "AddressAddedRule",
            event_bus=bus,
            event_pattern=events.EventPattern(source=["user-profile.api"], detail_type=["AddressAdded"]),
            targets=[targets.LambdaFunction(addresses_function)],
        )

        # The HTTP API hands each request straight to SQS or EventBridge: no function in between
        api = apigwv2.HttpApi(self, "ProfileApi")
        api.add_routes(
            path="/favourites",
            methods=[apigwv2.HttpMethod.POST],
            integration=HttpSqsIntegration(
                "FavouritesIntegration",
                queue=favourites.queue,
                parameter_mapping=apigwv2.ParameterMapping()
                .custom("QueueUrl", favourites.queue.queue_url)
                .custom("MessageBody", "$request.body"),
            ),
        )
        api.add_routes(
            path="/addresses",
            methods=[apigwv2.HttpMethod.POST],
            integration=HttpEventBridgeIntegration(
                "AddressesIntegration",
                event_bus_ref=bus.event_bus_ref,
                parameter_mapping=apigwv2.ParameterMapping()
                .custom("Source", "user-profile.api")
                .custom("DetailType", "AddressAdded")
                .custom("Detail", "$request.body"),
            ),
        )
        Validations.of(api).acknowledge(
            Acknowledgment(
                id="AwsSolutions-APIG4",
                reason="Public on purpose, so you can call it with curl. It holds only test data.",
            )
        )

        # Log every request the API receives, through the L1 stage underneath the L2
        access_logs = logs.LogGroup(
            self,
            "ProfileApiAccessLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        cfn_stage = api.default_stage.node.default_child
        cfn_stage.access_log_settings = apigwv2.CfnStage.AccessLogSettingsProperty(
            destination_arn=access_logs.log_group_arn,
            format=json.dumps(
                {
                    "requestId": "$context.requestId",
                    "routeKey": "$context.routeKey",
                    "status": "$context.status",
                    "integrationError": "$context.integrationErrorMessage",
                }
            ),
        )

        # What you need after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "TableName", value=self.table.table_name)
        CfnOutput(self, "FavouritesFailureQueueUrl", value=favourites.failures.queue.queue_url)

    def new_function(self, construct_id: str, handler: str, **kwargs) -> lambda_.Function:
        """A Python function with its own log group and role, that may write to the table."""
        log_group = logs.LogGroup(
            self,
            f"{construct_id}Logs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, f"{construct_id}Role", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)
        function = lambda_.Function(
            self,
            construct_id,
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler=handler,
            code=lambda_.Code.from_asset("functions"),
            layers=[self.powertools],
            timeout=Duration.seconds(10),
            role=role,
            log_group=log_group,
            environment={
                "TABLE_NAME": self.table.table_name,
                "POWERTOOLS_SERVICE_NAME": "user-profile",
            },
            **kwargs,
        )
        self.table.grant_write_data(function)
        Validations.of(function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )
        return function
