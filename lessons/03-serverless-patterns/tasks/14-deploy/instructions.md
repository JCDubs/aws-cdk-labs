## Deploy your service

Tested and checked: time to ship it. Preview what will be created first:

```bash
cdk diff UserProfile-{Language}
```

Then deploy, saving the stack's outputs to a file:

```bash
cdk deploy UserProfile-{Language} --outputs-file outputs.json
```

- **`--outputs-file outputs.json`** writes the stack's outputs to `outputs.json` in the project folder. The next two tasks read the API's URL from it.
- Before it changes anything, `cdk deploy` lists the IAM changes: each function's role and its permissions on the table, its log group and the queues; the roles API Gateway uses to send to SQS and EventBridge; and EventBridge's permission to invoke the addresses function. Read them, then type `y` and press Enter at `Do you wish to deploy these changes (y/n)?`.

It takes a few minutes. At the end, the output lists your three outputs, something like:

```text
Outputs:
UserProfile-{Language}.ApiUrl = https://abc123def4.execute-api.eu-west-2.amazonaws.com/
UserProfile-{Language}.FavouritesFailureQueueUrl = https://sqs.eu-west-2.amazonaws.com/...
UserProfile-{Language}.TableName = UserProfile-{Language}-ProfileTable...
```

Open `outputs.json` in the explorer to see the same values. Then press **Check**.
