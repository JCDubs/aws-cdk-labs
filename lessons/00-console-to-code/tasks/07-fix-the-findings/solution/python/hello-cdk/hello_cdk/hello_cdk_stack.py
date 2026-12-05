from aws_cdk import Acknowledgment, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct


class HelloCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Keep the function's logs for a week, and delete them with the stack
        log_group = logs.LogGroup(
            self,
            "HelloWorldLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # A role that can write to that log group and nothing else
        role = iam.Role(self, "HelloWorldRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)

        # Define the Lambda function resource
        my_function = lambda_.Function(
            self,
            "HelloWorldFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="index.handler",
            role=role,
            log_group=log_group,
            code=lambda_.Code.from_inline(
                "import json\n"
                "\n"
                "def handler(event, context):\n"
                "    return {'statusCode': 200, 'body': json.dumps('Hello World!')}\n"
            ),
        )
        Validations.of(my_function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )

        # Define the Lambda function URL resource
        my_function_url = my_function.add_function_url(auth_type=lambda_.FunctionUrlAuthType.NONE)

        # Define a CloudFormation output for your URL
        CfnOutput(self, "FunctionUrl", value=my_function_url.url)
