## Deploy your workflow

Tested and checked: time to ship it. Preview what will be created first:

```bash
cdk diff OrderWorkflow-{Language}
```

Then deploy it, with your email address in place of `you@example.com`:

```bash
cdk deploy OrderWorkflow-{Language} -c approverEmail=you@example.com --outputs-file outputs.json
```

- **`-c approverEmail=...`** sets the context value your stack reads, so the topic gets an email subscription. It lives on the command line, not in your code. Leave it out if you'd rather not get emails: you can find each task token in the console instead (task 11 shows where).
- **`--outputs-file outputs.json`** writes the stack's outputs (the state machine's ARN and the table's name) to `outputs.json` in the project folder.
- Before it changes anything, `cdk deploy` lists the IAM changes: the function's role, the state machine's role with its permissions on the table, function, topic and logs, and the topic's policy. It asks `Do you wish to deploy these changes (y/n)?`. Read them, then type `y` and press Enter.

It takes a minute or two. At the end, **Outputs** shows your state machine's ARN and table name.

### Confirm the subscription

If you gave an email address, look for an email from AWS Notifications called **AWS Notification - Subscription Confirmation**, and choose **Confirm subscription**. That's the tutorial's step 3. SNS won't send you anything else until you do. (It can take a minute to arrive. Check your junk folder.)

### Look at your workflow

Open the Step Functions console and choose your state machine (its name starts with `OrderWorkflow`). The **Definition** tab draws the graph the CDK wrote: `ReceiveOrder`, `SaveOrder`, the `CheckStock` map, the two choices and the approval. That's the graph the workshop builds by dragging states into Workflow Studio.

Then press **Check**.
