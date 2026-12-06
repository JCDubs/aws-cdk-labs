## Build a failure queue construct

Both patterns in this lesson end the same way when something keeps failing: the message or event goes to a queue, to wait for a person to look at it. And a failed message nobody knows about is as bad as a lost one, so every such queue needs an alarm.

That's a reusable idea, so you'll make it a **construct**: a class that groups AWS resources into one building block with its own name. `TableV2` and `HttpApi` are constructs AWS wrote. This one is yours.

### Write the construct

::: python
Create `user-profile/user_profile/failure_queue.py` (`touch user_profile/failure_queue.py` in the terminal, or **New file** in the explorer) and write:

```python
from aws_cdk import Duration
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
```
:::
::: typescript
Create `user-profile/lib/failure-queue.ts` (`touch lib/failure-queue.ts` in the terminal, or **New file** in the explorer) and write:

```typescript
import * as cdk from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import * as sqs from "aws-cdk-lib/aws-sqs";
import { Construct } from "constructs";

/** A queue where failed messages or events land, with an alarm that goes off when anything arrives. */
export class FailureQueue extends Construct {
  readonly queue: sqs.Queue;
  readonly alarm: cloudwatch.Alarm;

  constructor(scope: Construct, id: string) {
    super(scope, id);

    // Keep failures for the longest time SQS allows, so you have time to look at them
    this.queue = new sqs.Queue(this, "Queue", {
      retentionPeriod: cdk.Duration.days(14),
      enforceSSL: true,
    });

    // One failed message is one too many: alarm as soon as any are waiting
    this.alarm = this.queue
      .metricApproximateNumberOfMessagesVisible({ period: cdk.Duration.minutes(1) })
      .createAlarm(this, "Alarm", {
        threshold: 1,
        evaluationPeriods: 1,
        comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
        treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
        alarmDescription: "Messages have failed and are waiting in the failure queue.",
      });
  }
}
```
:::

- **`Construct`** is the base class. A construct takes a scope (where it sits in the tree) and an ID, then creates its resources with itself (`self` / `this`) as their scope. So the queue's path is `FailedAddresses/Queue`, and its logical ID in the template starts with `FailedAddressesQueue`.
- **The queue** keeps messages for 14 days, the longest SQS allows, so a failure that happens on a Friday is still there on Monday. **`enforce_ssl` / `enforceSSL`** adds a queue policy that refuses any request not made over TLS.
- **The alarm** watches `ApproximateNumberOfMessagesVisible`: how many messages are waiting. One is enough to set it off. `NOT_BREACHING` means "no data" counts as fine, because an empty queue may send no data at all.
- **`queue` and `alarm`** are public attributes, so the code that uses the construct can reach them: to send failures to the queue, or to hook the alarm up to a notification later.

### Use it

You'll use it twice. The first is for address events that fail; you'll connect it in task 10.

::: python
In `user_profile_stack.py`, import it after `from constructs import Construct`, with a blank line between them (your own modules go after other people's):

```python
from user_profile.failure_queue import FailureQueue
```

And add this after the favourites function:

```python
        # Where address events that keep failing will go (you'll connect it in task 10)
        failed_addresses = FailureQueue(self, "FailedAddresses")
```
:::
::: typescript
In `user-profile-stack.ts`, import it after the `constructs` import:

```typescript
import { FailureQueue } from "./failure-queue";
```

And add this after the favourites function:

```typescript
    // Where address events that keep failing will go (you'll connect it in task 10)
    const failedAddresses = new FailureQueue(this, "FailedAddresses");
```
:::

### Synthesise it

```bash
cdk synth
```

Your one line of stack code made three resources: an `AWS::SQS::Queue`, an `AWS::SQS::QueuePolicy` and an `AWS::CloudWatch::Alarm`. Find them in the template, then press **Check**.
