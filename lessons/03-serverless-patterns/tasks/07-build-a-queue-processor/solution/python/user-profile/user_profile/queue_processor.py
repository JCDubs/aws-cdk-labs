from aws_cdk import Duration
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_lambda_event_sources as sources
from aws_cdk import aws_sqs as sqs
from constructs import Construct

from user_profile.failure_queue import FailureQueue


class QueueProcessor(Construct):
    """A queue, a function that works through it in batches, and a failure queue for messages that keep failing."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        handler: lambda_.Function,
        batch_size: int = 10,
        max_receive_count: int = 3,
    ) -> None:
        super().__init__(scope, construct_id)

        # Fail at synth time, with a clear message, rather than at deploy time
        if not 1 <= batch_size <= 10:
            raise ValueError(f"batch_size must be between 1 and 10, not {batch_size}.")
        if not 1 <= max_receive_count <= 10:
            raise ValueError(f"max_receive_count must be between 1 and 10, not {max_receive_count}.")
        if handler.timeout is None:
            raise ValueError("Give the handler a timeout, so the queue's visibility timeout can be set from it.")

        self.failures = FailureQueue(self, "Failures")
        self.queue = sqs.Queue(
            self,
            "Queue",
            # AWS recommends at least six times the function's timeout
            visibility_timeout=Duration.seconds(handler.timeout.to_seconds() * 6),
            enforce_ssl=True,
            dead_letter_queue=sqs.DeadLetterQueue(queue=self.failures.queue, max_receive_count=max_receive_count),
        )

        # Lambda polls the queue and calls the handler with batches of messages
        handler.add_event_source(
            sources.SqsEventSource(self.queue, batch_size=batch_size, report_batch_item_failures=True)
        )
