## Create the project with cdk init

As in lesson 0, you start from an empty folder. In the terminal:

::: python

```bash
mkdir order-workflow
cd order-workflow
cdk init app --language python
```

When it's finished, switch the terminal to the project's virtual environment:

```bash
source .venv/bin/activate
```

(On Windows: `.venv\Scripts\activate`.) Your prompt now starts with `(.venv)`.

`cdk init` named everything after the folder: the stack class is `OrderWorkflowStack`, in `order_workflow/order_workflow_stack.py`.
:::
::: typescript

```bash
mkdir order-workflow
cd order-workflow
cdk init app --language typescript
```

`cdk init` named everything after the folder: the stack class is `OrderWorkflowStack`, in `lib/order-workflow-stack.ts`, and the entry point is `bin/order-workflow.ts`.
:::

### Rename the stack

::: python
Open `order-workflow/app.py`. Change the construct ID from `"OrderWorkflowStack"` to `"OrderWorkflow-Python"`, and delete the long comments:

```python
OrderWorkflowStack(app, "OrderWorkflow-Python")
```

:::
::: typescript
Open `order-workflow/bin/order-workflow.ts`. Change the construct ID from `'OrderWorkflowStack'` to `'OrderWorkflow-TypeScript'`, and delete the long comments:

```typescript
new OrderWorkflowStack(app, "OrderWorkflow-TypeScript");
```

:::

Ending the stack's name in your language means the Python and TypeScript versions can both be deployed at once. Check the new name:

```bash
cdk ls
```

It should print `OrderWorkflow-{Language}`. Then press **Check**.
