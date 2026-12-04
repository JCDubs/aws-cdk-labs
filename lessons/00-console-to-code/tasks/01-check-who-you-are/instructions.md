## Check who you're signed in as

Welcome! In this lesson you rebuild the AWS CDK [Hello World tutorial](https://docs.aws.amazon.com/cdk/v2/guide/hello-world.html): a Lambda function behind a public URL. Along the way you'll pick up the habits every later lesson uses: tests, cdk-nag guardrails, an automated lab check and clean-up.

### How this lab works

- The **tasks** are on the left. Work through them in order.
- These **instructions** tell you what to write and why.
- The **editor** below is a real CDK project on your machine (in the repo's `workspace/` folder). Files marked with a dot are the ones you'll change in the current task. Your changes save automatically.
- The **terminal** under the editor is a real shell, already in that project folder. You type every command yourself: `cdk synth`, `cdk deploy`, your tests. The CDK CLI, Deno and Python are set up for you.
- Press **Check** when you think you're done. A green tick means the task passed; otherwise the check tells you what's missing.
- Stuck? **Show solution** puts the answer in the editor.

### Your AWS credentials

The lab never asks for access keys. Everything (the CDK CLI and the checks) uses the credentials the start script was given, usually an IAM Identity Center (SSO) profile:

```bash
aws sso login --profile <name>
./start.sh --profile <name> --region <region>
```

Use an account you can experiment in, not production. If your session expires, run `aws sso login --profile <name>` in the terminal; there's no need to restart the lab.

### Your task

Click in the terminal and type these, pressing Enter after each:

```bash
cdk --version
aws sts get-caller-identity
```

The first shows the CDK CLI is ready. The second asks AWS who you are: you should see your account and the role you signed in with. If it says your token has expired, run `aws sso login --profile <name>` and try again.

Then have a look at the entry point of your CDK app in the editor.

::: python
`app.py` creates an **app**, adds one **stack** to it (`HelloCdkStack`, defined in `hello_cdk/hello_cdk_stack.py`) and calls `app.synth()`, which turns your code into a CloudFormation template.
:::
::: typescript
`bin/app.ts` creates an **app**, adds one **stack** to it (`HelloCdkStack`, defined in `lib/hello-cdk-stack.ts`) and calls `app.synth()`, which turns your code into a CloudFormation template. The lab runs TypeScript with Deno, so there's no build step.
:::

Press **Check**. It asks AWS who you are too, and passes if your credentials work.
