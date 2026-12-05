## Create the project with cdk init

Every CDK app starts the same way: an empty folder and `cdk init`. It creates a working project from a template, so you never write the boilerplate yourself.

### 1. Make a folder and move into it

```bash
mkdir hello-cdk
cd hello-cdk
```

The folder's name matters: `cdk init` uses it to name your stack class and files. `hello-cdk` becomes `HelloCdkStack`.

### 2. Create the app

::: python
```bash
cdk init app --language python
```
:::
::: typescript
```bash
cdk init app --language typescript
```
:::

- **`app`** is the template: a CDK app with one empty stack. (`cdk init --list` shows the others.)
- **`--language`** picks the language. The same command takes `typescript`, `python`, `java`, `csharp` or `go`.

It takes a few seconds, then lists what it made. The new files appear in the explorer, above the terminal.

::: python
| File | What it's for |
| --- | --- |
| `app.py` | The entry point: creates the **app** and adds your **stack** to it |
| `hello_cdk/hello_cdk_stack.py` | Your stack. You'll define your resources here |
| `tests/unit/test_hello_cdk_stack.py` | An example test |
| `cdk.json` | Tells the CDK CLI how to run your app (`python3 app.py`) and sets feature flags |
| `requirements.txt` | The libraries your app needs: `aws-cdk-lib` and `constructs` |
| `requirements-dev.txt` | Extra libraries for development, such as pytest |
| `.venv/` | A Python **virtual environment**, so this project's libraries don't mix with anything else on your machine |

`cdk init` created the virtual environment and installed `requirements.txt` into it. Switch this terminal to it, so `python` and `pip` mean the project's own:

```bash
source .venv/bin/activate
```

(On Windows: `.venv\Scripts\activate`.) Your prompt now starts with `(.venv)`. Do this each time you open a new terminal for the project.
:::
::: typescript
| File | What it's for |
| --- | --- |
| `bin/hello-cdk.ts` | The entry point: creates the **app** and adds your **stack** to it |
| `lib/hello-cdk-stack.ts` | Your stack. You'll define your resources here |
| `test/hello-cdk.test.ts` | An example test (Jest) |
| `cdk.json` | Tells the CDK CLI how to run your app (`npx tsc && npx tsx bin/hello-cdk.ts`: type-check, then run) and sets feature flags |
| `package.json` | The libraries your app needs (`aws-cdk-lib`, `constructs`) and the tools to build and test it |
| `tsconfig.json` | TypeScript compiler settings |
| `node_modules/` | The installed libraries. `cdk init` ran `npm install` for you |
:::

`cdk init` also runs `git init`, so your project starts as a Git repository. It skips that if Git isn't installed, or if the folder is already inside one (as it is when you run the lab from a clone of the repo).

### 3. Look at your app

```bash
cdk ls
```

`cdk ls` runs your app and lists its stacks: `HelloCdkStack`. That name comes from the **construct ID** in the entry point file.

### 4. Rename the stack

::: python
Open `hello-cdk/app.py`. Find `HelloCdkStack(app, "HelloCdkStack", ...)` and change the second argument, the construct ID, to `"HelloCdk-Python"`:

```python
HelloCdkStack(app, "HelloCdk-Python")
```

Leave the class name `HelloCdkStack` as it is: the ID names this *instance* of the class. You can delete the long comments while you're there.
:::
::: typescript
Open `hello-cdk/bin/hello-cdk.ts`. Find `new HelloCdkStack(app, 'HelloCdkStack', { ... })` and change the second argument, the construct ID, to `'HelloCdk-TypeScript'`:

```typescript
new HelloCdkStack(app, 'HelloCdk-TypeScript');
```

Leave the class name `HelloCdkStack` as it is: the ID names this *instance* of the class. You can delete the long comments while you're there.
:::

The stack's ID becomes its name in CloudFormation, and ending it in your language means the Python and TypeScript versions of this lesson can both be deployed at once. Run `cdk ls` again to see the new name, then press **Check**.
