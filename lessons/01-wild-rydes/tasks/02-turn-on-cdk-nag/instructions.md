## Turn on cdk-nag from the start

In lesson 0 you added cdk-nag after the function was written, and fixed what it found. This time switch it on **before** you write anything, so every finding shows up the moment you add the resource that causes it. That's the habit to keep: guardrails first.

::: python
```bash
pip install cdk-nag
```

Add a line `cdk-nag` to `wild-rydes/requirements.txt`. Then open `wild-rydes/app.py`, add the import:

```python
from cdk_nag import AwsSolutionsChecks
```

and, before `app.synth()`:

```python
# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))
```
:::
::: typescript
```bash
npm install cdk-nag
```

Open `wild-rydes/bin/wild-rydes.ts`, add the import:

```typescript
import { AwsSolutionsChecks } from "cdk-nag";
```

and, after the line that creates the stack:

```typescript
// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
```
:::

Now synthesise:

```bash
cdk synth
```

Your stack is empty, so there's nothing to find yet: the synth succeeds and prints a nearly empty template. From now on, every `cdk synth` runs the AWS Solutions rules. When one fails, the output names the rule (for example `AwsSolutions-S10`) and the resource, and the task you're on says how to fix or acknowledge it. Press **Check**.
