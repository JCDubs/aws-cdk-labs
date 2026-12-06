from aws_cdk import Aws, CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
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
            environment={
                "TABLE_NAME": table.table_name,
                "POWERTOOLS_SERVICE_NAME": "items-api",
            },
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

        # The URL to call, printed after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
