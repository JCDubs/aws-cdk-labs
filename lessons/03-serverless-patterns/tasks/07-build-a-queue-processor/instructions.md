## Build a queue processor construct

The favourites pattern needs a queue, a failure queue, the function reading from the queue in batches, and a few settings that are easy to get wrong. You'll wrap all of it in a second construct, **QueueProcessor**, which uses your FailureQueue inside it.

### Write the construct

::: python
Create `user-profile/user_profile/queue_processor.py` and write:

```python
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
```
:::
::: typescript
Create `user-profile/lib/queue-processor.ts` and write:

```typescript
import * as cdk from "aws-cdk-lib";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as sources from "aws-cdk-lib/aws-lambda-event-sources";
import * as sqs from "aws-cdk-lib/aws-sqs";
import { Construct } from "constructs";
import { FailureQueue } from "./failure-queue";

export interface QueueProcessorProps {
  /** The function that processes the queue's messages. */
  readonly handler: lambda.Function;
  /** How many messages the function gets at once, from 1 to 10. */
  readonly batchSize?: number;
  /** How many times a message is tried before it goes to the failure queue, from 1 to 10. */
  readonly maxReceiveCount?: number;
}

/** A queue, a function that works through it in batches, and a failure queue for messages that keep failing. */
export class QueueProcessor extends Construct {
  readonly queue: sqs.Queue;
  readonly failures: FailureQueue;

  constructor(scope: Construct, id: string, props: QueueProcessorProps) {
    super(scope, id);
    const batchSize = props.batchSize ?? 10;
    const maxReceiveCount = props.maxReceiveCount ?? 3;

    // Fail at synth time, with a clear message, rather than at deploy time
    if (batchSize < 1 || batchSize > 10) {
      throw new Error(`batchSize must be between 1 and 10, not ${batchSize}.`);
    }
    if (maxReceiveCount < 1 || maxReceiveCount > 10) {
      throw new Error(`maxReceiveCount must be between 1 and 10, not ${maxReceiveCount}.`);
    }
    if (!props.handler.timeout) {
      throw new Error("Give the handler a timeout, so the queue's visibility timeout can be set from it.");
    }

    this.failures = new FailureQueue(this, "Failures");
    this.queue = new sqs.Queue(this, "Queue", {
      // AWS recommends at least six times the function's timeout
      visibilityTimeout: cdk.Duration.seconds(props.handler.timeout.toSeconds() * 6),
      enforceSSL: true,
      deadLetterQueue: { queue: this.failures.queue, maxReceiveCount },
    });

    // Lambda polls the queue and calls the handler with batches of messages
    props.handler.addEventSource(
      new sources.SqsEventSource(this.queue, { batchSize, reportBatchItemFailures: true }),
    );
  }
}
```
:::

### What each part does

- **Props.** The construct takes the function that processes messages, and two optional settings with sensible defaults. Anyone using it gets a working, safe set-up by passing just the function.
- **Props validation.** SQS and Lambda accept a batch size of 1 to 10 for a queue like this, and a bad value would only fail at deploy time, minutes later, deep in CloudFormation's events. The construct refuses it at once, with a message that says what's wrong. You'll test that in task 13. (The upper limit for `max_receive_count` / `maxReceiveCount` is the construct's own rule: ten tries is plenty for this kind of work.)
- **The visibility timeout.** When Lambda takes a batch, SQS hides those messages for the queue's visibility timeout. If that's shorter than the function can run, a message can reappear and be processed twice while the first try is still going. AWS [recommends](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html) at least six times the function's timeout, so the construct works it out: 10 seconds × 6 = 60.
- **The dead-letter queue.** After a message has been received `max_receive_count` / `maxReceiveCount` times without being deleted, SQS moves it to the FailureQueue. That's SQS's own redrive policy: no code of yours runs.
- **`SqsEventSource`** makes Lambda poll the queue and call the function with batches. **`report_batch_item_failures` / `reportBatchItemFailures`** tells Lambda to read the list of failed messages your handler returns (task 4), so only those are retried.
- **`failures`** is public, so the stack can output the failure queue's URL later.

### Use it

::: python
In `user_profile_stack.py`, import it after the FailureQueue import:

```python
from user_profile.queue_processor import QueueProcessor
```

And add this line straight after the favourites function:

```python
        favourites = QueueProcessor(self, "Favourites", handler=favourites_function, max_receive_count=3)
```
:::
::: typescript
In `user-profile-stack.ts`, import it after the FailureQueue import:

```typescript
import { QueueProcessor } from "./queue-processor";
```

And add this straight after the favourites function:

```typescript
    const favourites = new QueueProcessor(this, "Favourites", {
      handler: favouritesFunction,
      maxReceiveCount: 3,
    });
```
:::

Try a batch size of 11 for a moment (`batch_size=11` / `batchSize: 11`) and run `cdk synth`: it stops at once with your message. Take it out again.

### Synthesise it

```bash
cdk synth
```

Find the queue with a `RedrivePolicy` (`maxReceiveCount: 3`) and `VisibilityTimeout: 60`, and the `AWS::Lambda::EventSourceMapping` with `FunctionResponseTypes: [ReportBatchItemFailures]`. You now have two alarms, one per failure queue. Then press **Check**.
