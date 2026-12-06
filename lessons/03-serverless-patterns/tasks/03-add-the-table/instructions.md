## Add the DynamoDB table

Both functions will save into one table. Each user can have many addresses and many favourites, so the table has two keys:

- **`userId`**, the **partition key**: which user the item belongs to.
- **`itemId`**, the **sort key**: which item it is, such as `address#home` or `favourite#property-1`.

Together they make each item unique, and one query on `userId` returns everything a user has saved. The `address#` and `favourite#` prefixes keep the two kinds of item apart in one table. (The workshop uses a table per kind; one table is a common DynamoDB choice when items are always read by user.)

::: python
Replace `user-profile/user_profile/user_profile_stack.py` with:

```python
from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from constructs import Construct


class UserProfileStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # One table for every user's addresses and favourites
        self.table = dynamodb.TableV2(
            self,
            "ProfileTable",
            partition_key=dynamodb.Attribute(name="userId", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="itemId", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )
```
:::
::: typescript
Replace `user-profile/lib/user-profile-stack.ts` with:

```typescript
import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import { Construct } from "constructs";

export class UserProfileStack extends cdk.Stack {
  private readonly table: dynamodb.TableV2;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // One table for every user's addresses and favourites
    this.table = new dynamodb.TableV2(this, "ProfileTable", {
      partitionKey: { name: "userId", type: dynamodb.AttributeType.STRING },
      sortKey: { name: "itemId", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
  }
}
```
:::

- **`self.table` / `this.table`** keeps the table on the stack object, not in a local variable, because a helper method you'll write in task 5 needs it too.
- **`RemovalPolicy.DESTROY`** deletes the table, and its items, when you destroy the stack at the end of the lesson. Keep the default (`RETAIN`) for real data.

### Synthesise it

```bash
cdk synth
```

Find the `AWS::DynamoDB::GlobalTable` in the template, with a `KeySchema` of `userId` (`HASH`) and `itemId` (`RANGE`). `HASH` and `RANGE` are DynamoDB's older names for the partition and sort keys. Then press **Check**.
