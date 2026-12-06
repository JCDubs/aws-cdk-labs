import json

from aws_cdk import Acknowledgment, Aws, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from constructs import Construct


class ItemsApiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The table the tutorial creates in the console: one item per id
        table = dynamodb.TableV2(
            self,
            "ItemsTable",
            partition_key=dynamodb.Attribute(name="id", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # The function's own log group, and a role that can only write there
        function_logs = logs.LogGroup(
            self,
            "ItemsFunctionLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, "ItemsFunctionRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        function_logs.grant_write(role)
        Validations.of(role).acknowledge(
            Acknowledgment(
                id="AwsSolutions-IAM5[Resource::*]",
                reason="X-Ray's PutTraceSegments and PutTelemetryRecords don't support resource-level permissions.",
            )
        )

        # Powertools for AWS Lambda, from the Lambda layer AWS publishes in every Region
        powertools = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "Powertools",
            f"arn:aws:lambda:{Aws.REGION}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python314-x86_64:44",
        )

        # One function handles every route, as in the tutorial
        items_function = lambda_.Function(
            self,
            "ItemsFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="items.handler",
            code=lambda_.Code.from_asset("functions"),
            layers=[powertools],
            tracing=lambda_.Tracing.ACTIVE,
            role=role,
            log_group=function_logs,
            environment={
                "TABLE_NAME": table.table_name,
                "POWERTOOLS_SERVICE_NAME": "items-api",
            },
        )
        Validations.of(items_function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )

        # Let the function read and write the table's items, and nothing else in DynamoDB
        table.grant_read_write_data(items_function)

        # The HTTP API, and one integration that sends every route to the function
        api = apigwv2.HttpApi(self, "ItemsApi")
        integration = HttpLambdaIntegration("ItemsIntegration", items_function)
        api.add_routes(
            path="/items",
            methods=[apigwv2.HttpMethod.GET, apigwv2.HttpMethod.PUT],
            integration=integration,
        )
        api.add_routes(
            path="/items/{id}",
            methods=[apigwv2.HttpMethod.GET, apigwv2.HttpMethod.DELETE],
            integration=integration,
        )
        Validations.of(api).acknowledge(
            Acknowledgment(
                id="AwsSolutions-APIG4",
                reason="Public on purpose, as in the tutorial, so you can call it with curl. It holds only test data.",
            )
        )

        # Log every request the API receives, through the L1 stage underneath the L2
        access_logs = logs.LogGroup(
            self,
            "ItemsApiAccessLogs",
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
                    "ip": "$context.identity.sourceIp",
                    "requestTime": "$context.requestTime",
                }
            ),
        )

        # The URL to call, printed after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
