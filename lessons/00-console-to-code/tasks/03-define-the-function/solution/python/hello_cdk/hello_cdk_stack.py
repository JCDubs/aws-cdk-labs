from aws_cdk import Stack
from aws_cdk import aws_lambda as lambda_
from constructs import Construct


class HelloCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Define the Lambda function resource
        my_function = lambda_.Function(
            self,
            "HelloWorldFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="index.handler",
            code=lambda_.Code.from_inline(
                "import json\n"
                "\n"
                "def handler(event, context):\n"
                "    return {'statusCode': 200, 'body': json.dumps('Hello World!')}\n"
            ),
        )
