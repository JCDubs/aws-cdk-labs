from aws_cdk import CfnOutput, Stack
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

        # Define the Lambda function URL resource
        my_function_url = my_function.add_function_url(auth_type=lambda_.FunctionUrlAuthType.NONE)

        # Define a CloudFormation output for your URL
        CfnOutput(self, "FunctionUrl", value=my_function_url.url)
