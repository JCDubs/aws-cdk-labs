# Lesson 0: From Console to Code, Your First CDK App and Pipeline

Rebuild the AWS CDK [Hello World tutorial](https://docs.aws.amazon.com/cdk/v2/guide/hello-world.html) in a notebook, then add the habits every later lesson relies on: tests, cdk-nag guardrails, an automated lab check and a keyless CI deploy role.

## What you'll build

A Lambda function behind a public function URL. It answers `"Hello World!"`, and after one change and a `cdk diff`, `"Hello CDK!"`. That's the tutorial's result. Around it you'll build:

- a hardened version of the tutorial's stack: its own log group with one week's retention, and a role that can only write to it;
- assertion tests that check the synthesised CloudFormation before anything is deployed;
- cdk-nag's AWS Solutions checks, with each finding fixed or acknowledged with a written reason;
- a **lab check**: code that calls the URL and fails if the answer is wrong;
- a GitHub Actions deploy role that trusts only your fork, through OpenID Connect (OIDC), so CI deploys without stored access keys.

## How the lesson is laid out

Pick **Python** or **TypeScript** on the lesson page. Both notebooks build the same stacks, in the same order:

| Section | What happens | Needs AWS? |
| --- | --- | --- |
| Before you start | How the notebook gets your credentials | |
| 1. Check who you are | Prints the account, identity and Region you'll deploy to | Yes |
| 2. Bootstrap | `cdk bootstrap`, once per account and Region | Yes |
| 3. The tutorial's stack | The AWS tutorial's code, unchanged | |
| 4. Run cdk-nag | See why the tutorial's version fails the checks | |
| 5. The hardened stack | Fix the findings | |
| 6. Test it | Assertions on the template | |
| 7. Synthesise | Build the cloud assembly with guardrails on | |
| 8. Deploy | `cdk deploy` of exactly what you tested | Yes |
| 9. Lab check | Call the URL and check the answer | Yes |
| 10. Change it | `"Hello CDK!"`, `cdk diff`, deploy, lab check again | Yes |
| 11. Ship it from CI | Create the GitHub OIDC deploy role, set up your fork | Yes (once) |
| 12. Clean up | `cdk destroy` | Yes |

Sections without AWS work offline, so you can read and run the code before you sign in.

## Before you start

- Everything in the repo's [Before you start](../../README.md#before-you-start) list.
- An AWS account you can experiment in. A sandbox account in an AWS Organization is ideal; avoid production.
- A profile for it, preferably IAM Identity Center (SSO): `aws configure sso`, then `aws sso login --profile <name>`.
- For section 11 only: a fork of this repo on GitHub.

## Run it

From the repo root:

```bash
./start.sh --profile <your-profile> --region <your-region>
```

Open **Lesson 0** on the home page and choose a language. Run the cells from top to bottom (Shift+Enter).

## Cost and clean-up

Lambda and function URL requests in this lesson fall well inside the AWS free tier. The log group keeps logs for one week. Section 12 deletes the stack, the function URL and the log group. The `CDKToolkit` bootstrap stack stays because every lesson uses it. If you deployed the GitHub deploy role, it stays too: delete the `GitHubDeployRole` stack from the CloudFormation console when you no longer need it.

The function URL is public while the stack exists, as in the AWS tutorial. Run the clean-up section when you finish.

## Next

Every later lesson reuses the habits from this one: an environment-agnostic stack, assertion tests, cdk-nag, a lab check and clean-up.
