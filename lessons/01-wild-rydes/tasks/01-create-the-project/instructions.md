## Create the project

In this lesson you rebuild the [Wild Rydes serverless web application workshop](https://webapp.serverlessworkshops.io/) in code. Wild Rydes is a (fictional) start-up that sends unicorns to pick riders up. The workshop builds it by hand in the AWS console, module by module:

1. **Static web hosting:** the website.
2. **User management:** riders register and sign in with Amazon Cognito.
3. **Serverless backend:** a Lambda function, `RequestUnicorn`, that picks a unicorn and records the ride in a DynamoDB table.
4. **RESTful API:** API Gateway puts the function on the web, for signed-in riders only.

You'll build the same four pieces in one CDK stack, test them, check them with cdk-nag, deploy them with one command and remove them with another. Where this lesson does something differently from the workshop, the task says so and why.

### 1. Make the project

Start from an empty folder, as in lesson 0:

::: python
```bash
mkdir wild-rydes
cd wild-rydes
cdk init app --language python
source .venv/bin/activate
```

The last line switches this terminal to the project's virtual environment (on Windows: `.venv\Scripts\activate`). Your prompt now starts with `(.venv)`.
:::
::: typescript
```bash
mkdir wild-rydes
cd wild-rydes
cdk init app --language typescript
```
:::

`cdk init` names everything after the folder, so your stack class is `WildRydesStack`. Lesson 0 explains each file it makes.

### 2. Rename the stack

::: python
Open `wild-rydes/app.py` and change the construct ID to `"WildRydes-Python"`:

```python
WildRydesStack(app, "WildRydes-Python")
```
:::
::: typescript
Open `wild-rydes/bin/wild-rydes.ts` and change the construct ID to `"WildRydes-TypeScript"`:

```typescript
new WildRydesStack(app, "WildRydes-TypeScript");
```
:::

You can delete the long comments while you're there. Then list your stacks:

```bash
cdk ls
```

You should see `WildRydes-{Language}`. Press **Check**.
