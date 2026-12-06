## Add the favourites function

This lesson has two functions, and both need the same things: the runtime, the code, a timeout, the table's name, permission to write to the table, and their own role and log group (lesson 2's fix for cdk-nag's IAM4 finding). Rather than write that twice, you'll write it once, in a **helper method** on the stack.

::: python
In `user-profile/user_profile/user_profile_stack.py`, replace the imports with:

```python
from aws_cdk import Aws, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct
```

Add this after the table, inside `__init__`:

```python
        # Powertools for AWS Lambda, from the Lambda layer AWS publishes in every Region
        self.powertools = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "Powertools",
            f"arn:aws:lambda:{Aws.REGION}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python314-x86_64:44",
        )

        # Favourites: the API puts each request on a queue, and a function saves them in batches
        favourites_function = self.new_function("FavouritesFunction", "favourites.handler")
```

Then add the helper as a new method of the class, after `__init__` (indented once, like `__init__`):

```python
    def new_function(self, construct_id: str, handler: str, **kwargs) -> lambda_.Function:
        """A Python function with its own log group and role, that may write to the table."""
        log_group = logs.LogGroup(
            self,
            f"{construct_id}Logs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, f"{construct_id}Role", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)
        function = lambda_.Function(
            self,
            construct_id,
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler=handler,
            code=lambda_.Code.from_asset("functions"),
            layers=[self.powertools],
            timeout=Duration.seconds(10),
            role=role,
            log_group=log_group,
            environment={
                "TABLE_NAME": self.table.table_name,
                "POWERTOOLS_SERVICE_NAME": "user-profile",
            },
            **kwargs,
        )
        self.table.grant_write_data(function)
        return function
```

- **The Powertools layer** is the one from lesson 2: AWS publishes Powertools as a Lambda layer in every Region, so you don't bundle it yourself. It includes the batch utility.
- **`handler="favourites.handler"`** is the `handler` function in `functions/favourites.py`. Both functions will share the `functions` folder as their code.
- **`**kwargs`** passes any other settings on to the function. You'll use it in task 10 for the addresses function's retries.
:::
::: typescript
In `user-profile/lib/user-profile-stack.ts`, add to the imports:

```typescript
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import * as logs from "aws-cdk-lib/aws-logs";
```

Add this after the table, inside the constructor:

```typescript
    // Favourites: the API puts each request on a queue, and a function saves them in batches
    const favouritesFunction = this.newFunction("FavouritesFunction", "functions/favourites.ts");
```

Then add the helper as a new method of the class, after the constructor:

```typescript
  /** A TypeScript function with its own log group and role, that may write to the table. */
  private newFunction(id: string, entry: string, extra: Partial<lambda.FunctionOptions> = {}): NodejsFunction {
    const logGroup = new logs.LogGroup(this, `${id}Logs`, {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, `${id}Role`, {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    logGroup.grantWrite(role);
    const fn = new NodejsFunction(this, id, {
      entry,
      runtime: lambda.Runtime.NODEJS_24_X,
      timeout: cdk.Duration.seconds(10),
      role,
      logGroup,
      environment: {
        TABLE_NAME: this.table.tableName,
        POWERTOOLS_SERVICE_NAME: "user-profile",
      },
      ...extra,
    });
    this.table.grantWriteData(fn);
    return fn;
  }
```

- **`NodejsFunction`** bundles `functions/favourites.ts` and the Powertools libraries it imports into one file with esbuild, as in lesson 2.
- **`extra`** passes any other settings on to the function. You'll use it in task 10 for the addresses function's retries.
:::

### What the helper gives every function

- **Its own log group**, kept for a week and deleted with the stack, and **its own role** that may only write to that log group. That's what cdk-nag asked for in lesson 2, done once.
- **A 10-second timeout.** Saving one item takes far less. The queue in task 7 works out its own timing from this number, so it matters more than it looks.
- **`TABLE_NAME`** in the environment, where the handler reads it.
- **`grant_write_data` / `grantWriteData`**: the functions only *add* items, so they get write access to this table and nothing else. Lesson 2's function needed read access too; these don't.

A method like this is the simplest kind of reuse: it only works inside this stack. In the next two tasks you'll write **constructs**, which you can reuse anywhere.

### Synthesise it

```bash
cdk synth
```

::: typescript
You'll see esbuild bundle the handler first.
:::
Find the `AWS::Lambda::Function`, with `Timeout: 10` and `TABLE_NAME` in its environment, and its role, with no `ManagedPolicyArns`. Then press **Check**.
