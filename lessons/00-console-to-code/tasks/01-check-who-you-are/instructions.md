## Check who you're signed in as

Welcome! In this lesson you rebuild the AWS CDK [Hello World tutorial](https://docs.aws.amazon.com/cdk/v2/guide/hello-world.html): a Lambda function behind a public URL. Along the way you'll pick up the habits every later lesson uses: tests, cdk-nag guardrails, an automated lab check and clean-up.

### How this lab works

- The **tasks** are on the left. Work through them in order.
- These **instructions** tell you what to write and why.
- The **editor** below is a real CDK project on your machine (in the repo's `workspace/` folder). Files marked with a dot are the ones you'll change in the current task. Your changes save automatically.
- Press **Check** when you think you're done. A green tick means the task passed; otherwise the check tells you what's missing.
- Stuck? **Show solution** puts the answer in the editor.

### Your AWS credentials

The lab never asks for access keys. Everything (the CDK CLI and the checks) uses the credentials the start script was given, usually an IAM Identity Center (SSO) profile:

```bash
aws sso login --profile <name>
./start.sh --profile <name> --region <region>
```

Use an account you can experiment in, not production. If your session expires, run `aws sso login` again in a terminal; there's no need to restart the lab.

### Your task

Nothing to write yet. Have a look at `app.py` in the editor: it's the entry point of your CDK app.

::: python
`app.py` creates an **app**, adds one **stack** to it (`HelloCdkStack`, defined in `hello_cdk/hello_cdk_stack.py`) and calls `app.synth()`, which turns your code into a CloudFormation template.
:::
::: typescript
`bin/app.ts` creates an **app**, adds one **stack** to it (`HelloCdkStack`, defined in `lib/hello-cdk-stack.ts`) and calls `app.synth()`, which turns your code into a CloudFormation template. The lab runs TypeScript with Deno, so there's no build step.
:::

Press **Check**. It asks AWS who you are and passes if your credentials work.
