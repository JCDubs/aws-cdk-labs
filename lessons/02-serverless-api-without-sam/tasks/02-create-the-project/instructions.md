## Create the project with cdk init

As in lesson 0, you start from an empty folder. In the terminal:

::: python
```bash
mkdir items-api
cd items-api
cdk init app --language python
```

When it's finished, switch the terminal to the project's virtual environment:

```bash
source .venv/bin/activate
```

(On Windows: `.venv\Scripts\activate`.) Your prompt now starts with `(.venv)`.

`cdk init` named everything after the folder: the stack class is `ItemsApiStack`, in `items_api/items_api_stack.py`.
:::
::: typescript
```bash
mkdir items-api
cd items-api
cdk init app --language typescript
```

`cdk init` named everything after the folder: the stack class is `ItemsApiStack`, in `lib/items-api-stack.ts`, and the entry point is `bin/items-api.ts`.
:::

### Rename the stack

::: python
Open `items-api/app.py`. Change the construct ID from `"ItemsApiStack"` to `"ItemsApi-Python"`, and delete the long comments:

```python
ItemsApiStack(app, "ItemsApi-Python")
```
:::
::: typescript
Open `items-api/bin/items-api.ts`. Change the construct ID from `'ItemsApiStack'` to `'ItemsApi-TypeScript'`, and delete the long comments:

```typescript
new ItemsApiStack(app, "ItemsApi-TypeScript");
```
:::

Ending the stack's name in your language means the Python and TypeScript versions can both be deployed at once. Check the new name:

```bash
cdk ls
```

It should print `ItemsApi-{Language}`. Then press **Check**.
