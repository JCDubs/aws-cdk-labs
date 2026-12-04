## Define the Lambda function

Time to write some CDK. You'll add a Lambda function to your stack, using the `Function` construct from the Lambda module. A **construct** is a building block: this one creates the function and the IAM role it runs with.

::: python
Open `hello-cdk/hello_cdk/hello_cdk_stack.py`. First import the Lambda module at the top of the file:

```python
from aws_cdk import aws_lambda as lambda_
```

(`lambda` is a reserved word in Python, hence `lambda_`.)

Then, inside `__init__`, after the `super().__init__(...)` line, define the function. (Replace the commented-out SQS example `cdk init` left there.)

```python
        # Define the Lambda function resource
        my_function = lambda_.Function(
            self,
            "HelloWorldFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="index.handler",
            code=lambda_.Code.from_inline(
                "import json\n"
                "\n"
                "def handler(event, context):\n"
                "    return {'statusCode': 200, 'body': json.dumps('Hello World!')}\n"
            ),
        )
```
:::
::: typescript
Open `hello-cdk/lib/hello-cdk-stack.ts`. First import the Lambda module at the top of the file:

```typescript
import * as lambda from "aws-cdk-lib/aws-lambda";
```

Then, inside the constructor, after the `super(scope, id, props);` line, define the function. (Replace the commented-out SQS example `cdk init` left there.)

```typescript
    // Define the Lambda function resource
    const myFunction = new lambda.Function(this, "HelloWorldFunction", {
      runtime: lambda.Runtime.NODEJS_24_X,
      handler: "index.handler",
      code: lambda.Code.fromInline(`
        exports.handler = async function(event) {
          return {
            statusCode: 200,
            body: JSON.stringify('Hello World!'),
          };
        };
      `),
    });
```
:::

### What each part does

- **The scope** (`self` / `this`) puts the function inside your stack, and **`"HelloWorldFunction"`** is its ID, unique within the stack.
- **`runtime`** is the language Lambda runs the code with. This is the newest *generally available* runtime; newer ones are still in preview.
- **`handler`** says which function to call: `handler` in the file `index`. Inline code always lands in a file called `index`.
- **`code`** is the function's source. Inline code is fine for a few lines; later lessons bundle real files.

### Synthesise it

In the terminal, type:

```bash
cdk synth
```

`cdk synth` runs your app and prints the CloudFormation template it produces. Scroll through it: your few lines of code became an `AWS::Lambda::Function` and an `AWS::IAM::Role` with a trust policy and a managed policy, all wired together. The template is also saved in the `cdk.out` folder.

Then press **Check**. It also confirms you ran `cdk synth` after your last change.
