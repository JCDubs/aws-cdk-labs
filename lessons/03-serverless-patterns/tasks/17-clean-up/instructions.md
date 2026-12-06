## Clean up

Delete everything the lesson deployed:

```bash
cdk destroy UserProfile-{Language}
```

It asks `Are you sure you want to delete: UserProfile-{Language} (y/n)?`. Type `y` and press Enter. It takes a few minutes.

What goes, and why:

- **The table and its items**, because it has `RemovalPolicy.DESTROY`. Without it, CloudFormation would keep the table, as it does by default for anything that holds data.
- **The queues, including any messages in the failure queues.** Queues are deleted with the stack by default. In a real service, you'd read a failure queue before you deleted it.
- **The event bus, the rule, the API, the functions, the roles and the alarms.**
- **The log groups**, because you gave each one `RemovalPolicy.DESTROY`.

The `CDKToolkit` bootstrap stack stays, because every lesson uses it. You can also delete `outputs.json` from your project: it describes a stack that no longer exists.

Press **Check** to confirm the stack has gone.
