## Give it a public URL

A **function URL** gives a Lambda function its own HTTPS endpoint, with no API Gateway needed. You'll add one, plus a stack **output** so the URL is printed when you deploy.

::: python
Add `CfnOutput` to the `aws_cdk` import at the top of the file:

```python
from aws_cdk import CfnOutput, Stack
```

Then add this after your function:

```python
        # Define the Lambda function URL resource
        my_function_url = my_function.add_function_url(auth_type=lambda_.FunctionUrlAuthType.NONE)

        # Define a CloudFormation output for your URL
        CfnOutput(self, "FunctionUrl", value=my_function_url.url)
```
:::
::: typescript
Add this after your function:

```typescript
    // Define the Lambda function URL resource
    const myFunctionUrl = myFunction.addFunctionUrl({
      authType: lambda.FunctionUrlAuthType.NONE,
    });

    // Define a CloudFormation output for your URL
    new cdk.CfnOutput(this, "FunctionUrl", { value: myFunctionUrl.url });
```
:::

### What this does

- **`add_function_url` / `addFunctionUrl`** creates the URL and the permission that lets it invoke your function.
- **`FunctionUrlAuthType.NONE`** makes the URL public: anyone with the link can call it. That's what the AWS tutorial does, and it's fine for a hello-world you'll delete at the end. For real APIs you'd use `AWS_IAM` or put an API in front.
- **`CfnOutput`** prints the URL after a deploy, and lets the later checks find it.

Run `cdk synth` in the terminal again and look for `AWS::Lambda::Url` and the `Outputs` section in the template, then press **Check**.

> **Tip:** press the Up arrow in the terminal to bring back the last command.
