## Deploy your stack

Tested and checked: time to ship it. `cdk deploy` synthesises your app and asks CloudFormation to create everything in it.

First, preview what will be created:

```bash
cdk diff HelloCdk-{Language}
```

Then deploy it:

```bash
cdk deploy HelloCdk-{Language}
```

Before it changes anything, `cdk deploy` shows the IAM changes (the role and its permissions, and the public URL) and asks `Do you wish to deploy these changes (y/n)?`. Read them, then type `y` and press Enter. In a pipeline, the pull request review plays this role and the deploy runs with `--require-approval never`.

It takes a minute or two. At the end, the output shows your function URL under **Outputs**.

Then press **Check**.
