## Deploy your API

Tested and checked: time to ship it. Preview what will be created first:

```bash
cdk diff ItemsApi-{Language}
```

Then deploy, saving the stack's outputs to a file:

```bash
cdk deploy ItemsApi-{Language} --outputs-file outputs.json
```

- **`--outputs-file outputs.json`** writes the stack's outputs (your `ApiUrl`) to `outputs.json` in the project folder. You'll use it in task 12, and a pipeline uses it the same way to find what it just deployed.
- Before it changes anything, `cdk deploy` lists the IAM changes: the function's role, its permissions on the table and log group, and API Gateway's permission to invoke the function. It asks `Do you wish to deploy these changes (y/n)?`. Read them, then type `y` and press Enter.

::: typescript
It bundles the handler again first. Only the bundled `index.js` is uploaded, not your `node_modules`.
:::

It takes a minute or two. At the end, the output shows your URL under **Outputs**, something like:

```text
Outputs:
ItemsApi-{Language}.ApiUrl = https://abc123def4.execute-api.eu-west-2.amazonaws.com/
```

Open `outputs.json` in the explorer to see the same value. Then press **Check**.
