from aws_cdk import Stack
from aws_cdk import aws_sqs as sqs
from constructs import Construct


class FixtureStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        sqs.Queue(self, "Queue")
