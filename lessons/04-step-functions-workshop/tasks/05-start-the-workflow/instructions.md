## Start the workflow: save the order

Time for the state machine. It starts with two states: one that reads the order, and one that saves it to DynamoDB.

::: python
In `order_workflow_stack.py`, change the imports to:

```python
from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_stepfunctions as sfn
from aws_cdk import aws_stepfunctions_tasks as tasks
from constructs import Construct
```

Then add this after the function:

```python
        # 1. Keep what the workflow needs in variables, then save the order
        receive_order = sfn.Pass.jsonata(
            self,
            "ReceiveOrder",
            assign={
                "orderId": "{% $states.input.orderId %}",
                "items": "{% $states.input.items %}",
                "total": "{% $sum($states.input.items.(price * quantity)) %}",
            },
        )
        save_order = tasks.DynamoPutItem.jsonata(
            self,
            "SaveOrder",
            table=table,
            item={
                "orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}"),
                "status": tasks.DynamoAttributeValue.from_string("RECEIVED"),
                "total": tasks.DynamoAttributeValue.number_from_string("{% $string($total) %}"),
            },
        )

        # The state machine, with every state written in JSONata
        state_machine = sfn.StateMachine(
            self,
            "OrderWorkflow",
            definition_body=sfn.DefinitionBody.from_chainable(receive_order.next(save_order)),
            query_language=sfn.QueryLanguage.JSONATA,
        )

        CfnOutput(self, "StateMachineArn", value=state_machine.state_machine_arn)
        CfnOutput(self, "TableName", value=table.table_name)
```

:::
::: typescript
In `order-workflow-stack.ts`, add to the imports:

```typescript
import * as sfn from "aws-cdk-lib/aws-stepfunctions";
import * as tasks from "aws-cdk-lib/aws-stepfunctions-tasks";
```

Then add this after the function:

```typescript
// 1. Keep what the workflow needs in variables, then save the order
const receiveOrder = sfn.Pass.jsonata(this, "ReceiveOrder", {
  assign: {
    orderId: "{% $states.input.orderId %}",
    items: "{% $states.input.items %}",
    total: "{% $sum($states.input.items.(price * quantity)) %}",
  },
});
const saveOrder = tasks.DynamoPutItem.jsonata(this, "SaveOrder", {
  table,
  item: {
    orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}"),
    status: tasks.DynamoAttributeValue.fromString("RECEIVED"),
    total: tasks.DynamoAttributeValue.numberFromString("{% $string($total) %}"),
  },
});

// The state machine, with every state written in JSONata
const stateMachine = new sfn.StateMachine(this, "OrderWorkflow", {
  definitionBody: sfn.DefinitionBody.fromChainable(receiveOrder.next(saveOrder)),
  queryLanguage: sfn.QueryLanguage.JSONATA,
});

new cdk.CfnOutput(this, "StateMachineArn", { value: stateMachine.stateMachineArn });
new cdk.CfnOutput(this, "TableName", { value: table.tableName });
```

:::

### What each part does

- **`aws_stepfunctions`** holds the states (Pass, Choice, Map, Fail) and the state machine. **`aws_stepfunctions_tasks`** holds the Task states that call other services: Lambda, DynamoDB, SNS and many more.
- **`.jsonata(...)`** makes a state that uses JSONata. Anything between `{%` and `%}` is a JSONata expression, worked out while the workflow runs. `$states.input` is the state's input: the order, for the first state.
- **`assign`** sets **variables**. `ReceiveOrder` keeps the order's id, its items and its total, so any later state can use `$orderId`, `$items` and `$total`. Without variables, you'd have to pass everything from state to state in the input and output.
- **`$sum($states.input.items.(price * quantity))`** multiplies each item's price by its quantity and adds them up. That's JSONata doing in one line what would otherwise need a Lambda function.
- **`DynamoPutItem`** calls DynamoDB's `PutItem` straight from the workflow. This is a **direct SDK integration**: no function to write, deploy or pay for. DynamoDB wants each value with its type, so `from_string` / `fromString` gives a string (`S`) and `number_from_string` / `numberFromString` a number (`N`), which DynamoDB still expects written as a string: hence `$string($total)`.
- **`.next(...)`** chains one state to the next. The CDK turns the chain into Amazon States Language.
- **`query_language` / `queryLanguage`** sets JSONata as the default for the whole state machine.
- **No role.** The CDK creates one for the state machine and, because `SaveOrder` names the table, grants it `dynamodb:PutItem` on that table and nothing else.

### Synthesise it

```bash
cdk synth
```

Find the `AWS::StepFunctions::StateMachine` and its `DefinitionString`. That's the ASL the workshop has you paste into Workflow Studio, with the table's name filled in by a `Ref`. You wrote it in your own language instead, with your editor checking every name.

Then press **Check**.
