from aws_cdk import Acknowledgment, Duration, Validations
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_sqs as sqs
from constructs import Construct


class FailureQueue(Construct):
    """A queue where failed messages or events land, with an alarm that goes off when anything arrives."""

    def __init__(self, scope: Construct, construct_id: str) -> None:
        super().__init__(scope, construct_id)

        # Keep failures for the longest time SQS allows, so you have time to look at them
        self.queue = sqs.Queue(
            self,
            "Queue",
            retention_period=Duration.days(14),
            enforce_ssl=True,
        )

        # One failed message is one too many: alarm as soon as any are waiting
        self.alarm = self.queue.metric_approximate_number_of_messages_visible(
            period=Duration.minutes(1),
        ).create_alarm(
            self,
            "Alarm",
            threshold=1,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
            alarm_description="Messages have failed and are waiting in the failure queue.",
        )

        Validations.of(self.queue).acknowledge(
            Acknowledgment(
                id="AwsSolutions-SQS3",
                reason="This queue is where failures end up, so it has no dead-letter queue of its own.",
            )
        )
