## Turn on cdk-nag

Your stack works, but is it any good? [cdk-nag](https://github.com/cdklabs/cdk-nag) checks a CDK app against rule packs every time it synthesises. The **AWS Solutions** pack is a good default: it flags things like broad IAM permissions, missing encryption and logs kept forever.

You switch it on once, for the whole app, using CDK's `Validations` feature.

::: python
Open `app.py`. Add the import:

```python
from cdk_nag import AwsSolutionsChecks
```

Then, after the line that creates `HelloCdkStack` and before `app.synth()`:

```python
# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))
```
:::
::: typescript
Open `bin/app.ts`. Add the import:

```typescript
import { AwsSolutionsChecks } from "cdk-nag";
```

Then, after the line that creates `HelloCdkStack` and before `app.synth()`:

```typescript
// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
```
:::

Run `cdk synth` in the terminal. This time it **fails**, and that's the point: the output lists what cdk-nag found. You should see two findings:

- **AwsSolutions-IAM4:** the function's role uses the AWS managed policy `AWSLambdaBasicExecutionRole`, which lets it write to *any* log group.
- **AwsSolutions-L1:** the function doesn't use the newest runtime.

The full report is also saved in `cdk.out/validation-report.json`. Press **Check** once you can see the findings. You'll fix them in the next task.
