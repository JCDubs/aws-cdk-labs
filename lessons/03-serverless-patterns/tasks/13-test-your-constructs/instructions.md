## Test your constructs

A construct is a promise: "use me, and you get a queue with a dead-letter queue, the right timeout, batch failure reporting and an alarm". Tests keep that promise when someone changes it later.

The best way to test a construct is **on its own**: put it in an empty stack with a small stand-in function, and check what it makes. Then the tests don't depend on the rest of your app, and they'd still work if you moved the construct into a library for other teams.

::: python
Create `user-profile/tests/unit/test_queue_processor.py` and write:

```python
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
```

Now add two tests of your own:

- `test_failure_queue_has_an_alarm`: the template has an `AWS::CloudWatch::Alarm` with `MetricName` `ApproximateNumberOfMessagesVisible` and `Threshold` `1`.
- `test_rejects_a_batch_size_over_ten`: `make_template(batch_size=11)` raises a `ValueError`. Use `with pytest.raises(ValueError, match="batch_size"):` around the call.

Then install the development libraries and run all the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```
:::
::: typescript
Create `user-profile/test/queue-processor.test.ts` and write:

```typescript
import * as cdk from "aws-cdk-lib";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { Match, Template } from "aws-cdk-lib/assertions";
import { QueueProcessor, QueueProcessorProps } from "../lib/queue-processor";

// A stack with nothing in it but a QueueProcessor and a small function
function makeTemplate(props: Partial<QueueProcessorProps> = {}): Template {
  const stack = new cdk.Stack();
  const handler = new lambda.Function(stack, "Handler", {
    runtime: lambda.Runtime.NODEJS_24_X,
    handler: "index.handler",
    code: lambda.Code.fromInline("exports.handler = async () => {};"),
    timeout: cdk.Duration.seconds(10),
  });
  new QueueProcessor(stack, "Processor", { handler, ...props });
  return Template.fromStack(stack);
}

test("messages go to the failure queue after three tries", () => {
  makeTemplate().hasResourceProperties("AWS::SQS::Queue", {
    RedrivePolicy: { maxReceiveCount: 3, deadLetterTargetArn: Match.anyValue() },
  });
});

test("the visibility timeout is six times the function's timeout", () => {
  makeTemplate().hasResourceProperties("AWS::SQS::Queue", { VisibilityTimeout: 60 });
});

test("the function reports batch item failures", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::EventSourceMapping", {
    BatchSize: 10,
    FunctionResponseTypes: ["ReportBatchItemFailures"],
  });
});
```

Now add two tests of your own:

- `"the failure queue has an alarm"`: the template has an `AWS::CloudWatch::Alarm` with `MetricName` `ApproximateNumberOfMessagesVisible` and `Threshold` `1`.
- `"rejects a batch size over ten"`: `makeTemplate({ batchSize: 11 })` throws. Use `expect(() => makeTemplate({ batchSize: 11 })).toThrow(/batchSize/);`.

Then run all the tests:

```bash
npm test
```
:::

### What's new

- **A stand-in function.** The construct needs a function, but not *your* function. A one-line inline function keeps the test fast and focused.
- **The defaults are tested too.** The first three tests pass no props, so they check what someone gets by default: three tries, 60 seconds, batches of ten.
- **Testing a refusal.** The last test proves that bad props stop the synth with your message, rather than failing later in CloudFormation. If someone removes the check, this test fails.
::: python
- **`Match.any_value()`** accepts whatever the dead-letter queue's ARN turns out to be.
- `cdk init`'s own sample test, in `test_user_profile_stack.py`, still passes, so you can leave it or delete it.
:::
::: typescript
- **`Match.anyValue()`** accepts whatever the dead-letter queue's ARN turns out to be.
- `cdk init`'s own sample test, in `user-profile.test.ts`, is empty and still passes, so you can leave it or delete it.
:::

Make all five pass, then press **Check**: it runs them too.
