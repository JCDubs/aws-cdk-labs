## Add the table and the function

The workflow needs somewhere to keep orders, and the stock function from task 3. Both should look familiar from lesson 2.

::: python
Open `order-workflow/order_workflow/order_workflow_stack.py` and replace it with:

```python
from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from constructs import Construct


class OrderWorkflowStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Every order, keyed on its id
        table = dynamodb.TableV2(
            self,
            "OrdersTable",
            partition_key=dynamodb.Attribute(name="orderId", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # The stock service the workflow calls for each item
        check_stock_function = lambda_.Function(
            self,
            "CheckStockFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="check_stock.handler",
            code=lambda_.Code.from_asset("functions"),
        )
```

- **`Code.from_asset("functions")`** zips the `functions` folder and uploads it with the stack. The handler has no libraries to install, so a plain folder is all it needs.
- **`handler="check_stock.handler"`** means "the `handler` function in `check_stock.py`".
:::
::: typescript
`NodejsFunction` bundles TypeScript handlers with esbuild. Install it first:

```bash
npm install --save-dev esbuild
```

Then open `order-workflow/lib/order-workflow-stack.ts` and replace it with:

```typescript
import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import { Construct } from "constructs";

export class OrderWorkflowStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // Every order, keyed on its id
    const table = new dynamodb.TableV2(this, "OrdersTable", {
      partitionKey: { name: "orderId", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // The stock service the workflow calls for each item
    const checkStockFunction = new NodejsFunction(this, "CheckStockFunction", {
      entry: "functions/check-stock.ts",
      runtime: lambda.Runtime.NODEJS_24_X,
    });
  }
}
```

- **`NodejsFunction`** compiles `functions/check-stock.ts` and bundles it into one small JavaScript file when you synthesise.
- **`entry`** is the handler file, relative to the project folder.
:::

### What each part does

- **The table** is keyed on `orderId`. The workflow will write each order here, then update its status. `RemovalPolicy.DESTROY` deletes it, and the orders, when you destroy the stack.
- **The runtime** is the newest generally available one. A newer one is in preview; cdk-nag will ask about that in task 8.
- **No environment variables and no grants.** In lesson 2, the function read and wrote the table, so it needed its name and a grant. Here the function only answers questions about stock. The **state machine** will talk to the table, so the grants go to the state machine.

### Synthesise it

```bash
cdk synth
```

Look for an `AWS::DynamoDB::GlobalTable` and an `AWS::Lambda::Function` in the output. Then press **Check**.
