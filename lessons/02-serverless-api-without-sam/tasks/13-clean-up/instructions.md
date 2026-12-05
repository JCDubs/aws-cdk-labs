## Clean up

Delete the stack, so the public API disappears and nothing keeps costing money. In the terminal:

```bash
cdk destroy ItemsApi-{Language}
```

It asks `Are you sure you want to delete: ItemsApi-{Language} (y/n)?`. Type `y` and press Enter.

That one command does the tutorial's whole step 8: the API, the function, its role, the table and both log groups go. The table and log groups go because you gave them `RemovalPolicy.DESTROY`; without it, CloudFormation would keep them, and their data, after the stack had gone.

Then delete `outputs.json` from your project (`rm outputs.json`, or `Remove-Item outputs.json` in PowerShell). It points at an API that no longer exists, so your integration test would fail instead of skipping.

What stays behind: the **CDKToolkit** bootstrap stack from lesson 0, which every lesson uses.

Press **Check** once the destroy has finished.

### Well done

You've rebuilt the tutorial's CRUD API without a console or a SAM template: a table, a tested handler with structured logs, an HTTP API with an access log, least-privilege permissions, cdk-nag, a lab check and an integration test. And you've removed it all with one command.
