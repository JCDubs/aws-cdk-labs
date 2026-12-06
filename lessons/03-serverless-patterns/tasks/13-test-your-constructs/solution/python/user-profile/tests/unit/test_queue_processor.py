import aws_cdk as cdk
import pytest
from aws_cdk import aws_lambda as lambda_
from aws_cdk.assertions import Match, Template

from user_profile.queue_processor import QueueProcessor


def make_template(**props) -> Template:
    """A stack with nothing in it but a QueueProcessor and a small function."""
    stack = cdk.Stack()
    handler = lambda_.Function(
        stack,
        "Handler",
        runtime=lambda_.Runtime.PYTHON_3_14,
        handler="index.handler",
        code=lambda_.Code.from_inline("def handler(event, context):\n    pass"),
        timeout=cdk.Duration.seconds(10),
    )
    QueueProcessor(stack, "Processor", handler=handler, **props)
    return Template.from_stack(stack)


def test_messages_go_to_the_failure_queue_after_three_tries():
    make_template().has_resource_properties(
        "AWS::SQS::Queue",
        {"RedrivePolicy": {"maxReceiveCount": 3, "deadLetterTargetArn": Match.any_value()}},
    )


def test_visibility_timeout_is_six_times_the_function_timeout():
    make_template().has_resource_properties("AWS::SQS::Queue", {"VisibilityTimeout": 60})


def test_function_reports_batch_item_failures():
    make_template().has_resource_properties(
        "AWS::Lambda::EventSourceMapping",
        {"BatchSize": 10, "FunctionResponseTypes": ["ReportBatchItemFailures"]},
    )


def test_failure_queue_has_an_alarm():
    make_template().has_resource_properties(
        "AWS::CloudWatch::Alarm",
        {"MetricName": "ApproximateNumberOfMessagesVisible", "Threshold": 1},
    )


def test_rejects_a_batch_size_over_ten():
    with pytest.raises(ValueError, match="batch_size"):
        make_template(batch_size=11)
