from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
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
