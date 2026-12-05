## Check who you're signed in as

Your first commands check that the tools are ready and that you're signed in to the right AWS account.

The **terminal** at the bottom right is a real shell, already in your folder for this lesson. The **explorer** above it is empty for now: in the next task you'll create a CDK project there with `cdk init`.

### Your AWS credentials

The lab never asks for access keys. Everything (the CDK CLI and the checks) uses the AWS profile the lab was started with, ideally an IAM Identity Center (SSO) profile. In the desktop app, you choose it in **Settings and tools**; from the repo, it's `./start.sh --profile <name> --region <region>`.

No profile yet? Create one in this terminal with `aws configure sso`, then choose it in Settings. Use an account you can experiment in, not production. If your session expires, run `aws sso login --profile <name>` in the terminal; there's no need to restart the lab.

### Your task

Click in the terminal and type these, pressing Enter after each:

```bash
cdk --version
aws sts get-caller-identity
```

The first shows the CDK CLI is ready. The second asks AWS who you are: you should see your account and the role you signed in with. If it says your token has expired, run `aws sso login --profile <name>` and try again.


Press **Check**. It asks AWS who you are too, and passes if your credentials work.
