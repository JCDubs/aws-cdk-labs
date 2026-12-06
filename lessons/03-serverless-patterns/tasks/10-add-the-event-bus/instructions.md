## Add the event bus and its rule

Three pieces: a **bus** that receives the events, the **function** that saves addresses, and a **rule** that sends matching events from the bus to the function. Then you'll catch what fails.

::: python
In `user_profile_stack.py`, add to the imports:

```python
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_lambda_destinations as destinations
```

Replace the two failure queue lines you added in task 6 with:

```python
        # Addresses: the API puts each request on an event bus, and a rule sends it to a function
        bus = events.EventBus(self, "ProfileBus")
        failed_addresses = FailureQueue(self, "FailedAddresses")
        addresses_function = self.new_function(
            "AddressesFunction",
            "addresses.handler",
            retry_attempts=2,
            on_failure=destinations.SqsDestination(failed_addresses.queue),
        )
        events.Rule(
            self,
            "AddressAddedRule",
            event_bus=bus,
            event_pattern=events.EventPattern(source=["user-profile.api"], detail_type=["AddressAdded"]),
            targets=[targets.LambdaFunction(addresses_function)],
        )
```
:::
::: typescript
In `user-profile-stack.ts`, add to the imports:

```typescript
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as destinations from "aws-cdk-lib/aws-lambda-destinations";
```

Replace the two failure queue lines you added in task 6 with:

```typescript
    // Addresses: the API puts each request on an event bus, and a rule sends it to a function
    const bus = new events.EventBus(this, "ProfileBus");
    const failedAddresses = new FailureQueue(this, "FailedAddresses");
    const addressesFunction = this.newFunction("AddressesFunction", "functions/addresses.ts", {
      retryAttempts: 2,
      onFailure: new destinations.SqsDestination(failedAddresses.queue),
    });
    new events.Rule(this, "AddressAddedRule", {
      eventBus: bus,
      eventPattern: { source: ["user-profile.api"], detailType: ["AddressAdded"] },
      targets: [new targets.LambdaFunction(addressesFunction)],
    });
```
:::

### What each part does

- **`EventBus`** is a bus of your own. Every account has a `default` bus, where AWS services send their events; a custom bus keeps your application's events apart and lets you control who may send to it.
- **The rule's event pattern** matches events whose `source` is `user-profile.api` *and* whose `detail-type` is `AddressAdded`. Other events on the bus pass it by. Adding a second listener later (say, to check postcodes) is another rule: the API and this function don't change.
- **`targets.LambdaFunction`** sends each matching event to the function, and adds a permission that lets EventBridge invoke it.
- **`retry_attempts` / `retryAttempts`.** For asynchronous calls, Lambda retries a failed event up to twice by default, with a pause between tries. You're setting it explicitly so the next reader knows it was a choice.
- **`on_failure` / `onFailure`** is an [on-failure destination](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-retain-records.html): after the last retry, Lambda sends a record to your FailedAddresses queue, with the original event and the error. The CDK gives the function's role permission to send to it.

### Two ways to catch failures

| | Favourites (SQS) | Addresses (EventBridge) |
| --- | --- | --- |
| Who retries | SQS, by making the message visible again | Lambda, for asynchronous invocations |
| How many tries | `max_receive_count` / `maxReceiveCount` on the queue | `retry_attempts` / `retryAttempts` on the function |
| Where failures go | The queue's dead-letter queue | The function's on-failure destination |
| What you set it up with | Your QueueProcessor | Your FailureQueue and an `SqsDestination` |

Both end in a FailureQueue with an alarm, so you hear about either kind the same way.

### Synthesise it

```bash
cdk synth
```

Find the `AWS::Events::Rule` with its `EventPattern`, and the `AWS::Lambda::EventInvokeConfig` with `MaximumRetryAttempts: 2` and an `OnFailure` destination. Then press **Check**.
