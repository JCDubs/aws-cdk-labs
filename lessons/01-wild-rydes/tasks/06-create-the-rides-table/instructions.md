## Create the Rides table

Every ride is saved in a DynamoDB table called `Rides`, with a partition key `RideId` of type String, as in the workshop.

::: python
Add the import:

```python
from aws_cdk import aws_dynamodb as dynamodb
```

Then, after the app client:

```python
        # Rides: one item per ride, keyed by its ID
        rides = dynamodb.TableV2(
            self,
            "Rides",
            partition_key=dynamodb.Attribute(name="RideId", type=dynamodb.AttributeType.STRING),
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )
```
:::
::: typescript
Add the import:

```typescript
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
```

Then, after the app client:

```typescript
    // Rides: one item per ride, keyed by its ID
    const rides = new dynamodb.TableV2(this, "Rides", {
      partitionKey: { name: "RideId", type: dynamodb.AttributeType.STRING },
      pointInTimeRecoverySpecification: { pointInTimeRecoveryEnabled: true },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
```
:::

What each part does:

- **`TableV2`** is the CDK's current DynamoDB table construct. It synthesises an `AWS::DynamoDB::GlobalTable` (a table that can later get replicas in other Regions, with none for now) and uses on-demand billing by default, so you pay per request and nothing while it's idle.
- **Only the key is declared.** DynamoDB doesn't need the other attributes (`User`, `Unicorn`, `RequestTime`) up front: each item can carry whatever the function writes.
- **Point-in-time recovery** lets you restore the table to any second in the last 35 days. cdk-nag asks for it (**DDB3**), and turning it on is cheaper than explaining why not.
- **`RemovalPolicy.DESTROY`** deletes the table, and its rides, with the stack. The CDK keeps tables by default.

Unlike the workshop, the table has no fixed name: you don't set `table_name` / `tableName`, so CloudFormation gives it a unique name such as `WildRydes-{Language}-Rides...`. That's what lets the Python and TypeScript stacks live side by side. The next task passes the real name to the function.

Run `cdk synth` (it should succeed straight away), then press **Check**.
