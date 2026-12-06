## Add the DynamoDB table

Step 1 of the tutorial creates a table called `http-crud-tutorial-items` with the partition key `id`. Here it is in code.

::: python
Open `items-api/items_api/items_api_stack.py` and replace it with:

```python
from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from constructs import Construct


class ItemsApiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The table the tutorial creates in the console: one item per id
        table = dynamodb.TableV2(
            self,
            "ItemsTable",
            partition_key=dynamodb.Attribute(name="id", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )
```
:::
::: typescript
Open `items-api/lib/items-api-stack.ts` and replace it with:

```typescript
import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import { Construct } from "constructs";

export class ItemsApiStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // The table the tutorial creates in the console: one item per id
    const table = new dynamodb.TableV2(this, "ItemsTable", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
  }
}
```
:::

### What each part does

- **`TableV2`** is the CDK's current DynamoDB table construct. It's billed **on demand** unless you say otherwise: you pay per request, with nothing to size up front, which suits an API that's mostly idle.
- **The partition key** `id`, a string, is how DynamoDB finds an item. Every item needs one, and no two items share one.
- **No table name.** The tutorial names its table. You leave it to CloudFormation, which makes a unique name from the stack and the construct ID. That's why two copies of this stack can live in one account. The function will learn the name from an environment variable.
- **`RemovalPolicy.DESTROY`** deletes the table, and its items, when you destroy the stack. CloudFormation *keeps* tables by default, so you don't lose data by accident. For a lab, deleting is what you want; for production data, it isn't.

### Synthesise it

```bash
cdk synth
```

Look for the table in the output. Its type is `AWS::DynamoDB::GlobalTable`, not `AWS::DynamoDB::Table`: `TableV2` uses the newer resource type, which can add replicas in other Regions later without replacing the table. With one Region, as here, it's an ordinary table.

Then press **Check**.
