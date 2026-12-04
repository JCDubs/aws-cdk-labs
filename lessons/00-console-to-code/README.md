# Lesson 0: From Console to Code, Your First CDK App and Pipeline

Rebuild the AWS CDK [Hello World tutorial](https://docs.aws.amazon.com/cdk/v2/guide/hello-world.html) by writing the code yourself, then add the habits every later lesson relies on: tests, cdk-nag guardrails, an automated lab check and a keyless CI deploy role.

## What you'll build

A Lambda function behind a public function URL. It answers `"Hello World!"`, and after one change and a `cdk diff`, `"Hello CDK!"`. That's the tutorial's result. Around it you'll build:

- a hardened version of the tutorial's stack: its own log group with one week's retention, and a role that can only write to it;
- assertion tests that check the synthesised CloudFormation before anything is deployed;
- cdk-nag's AWS Solutions checks, with each finding fixed or acknowledged with a written reason;
- a **lab check**: code that calls the URL and fails if the answer is wrong;
- a GitHub Actions deploy role that trusts only your fork, through OpenID Connect (OIDC), so CI deploys without stored access keys.

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stacks, in the same order. Each task has instructions, a file to write in the editor and a **Check** button.

| Task                             | What you do                                                         | Needs AWS? |
| -------------------------------- | ------------------------------------------------------------------- | ---------- |
| 1. Check who you're signed in as | Look at the app file; the check confirms your credentials work      | Yes        |
| 2. Bootstrap your account        | `cdk bootstrap`, once per account and Region                        | Yes        |
| 3. Define the Lambda function    | Write the tutorial's function                                       |            |
| 4. Give it a public URL          | Add a function URL and an output                                    |            |
| 5. Turn on cdk-nag               | Add the AWS Solutions checks and read what they find                |            |
| 6. Fix what cdk-nag found        | A log group, a least-privilege role and one written acknowledgement |            |
| 7. Test your stack               | Assertion tests on the template                                     |            |
| 8. Deploy your stack             | `cdk deploy` of exactly what you tested                             | Yes        |
| 9. Call your function            | The lab check calls your URL                                        | Yes        |
| 10. Change it, diff it, ship it  | `"Hello CDK!"`, `cdk diff`, deploy, check again                     | Yes        |
| 11. Bonus: a GitHub deploy role  | The OIDC role CI deploys with (your machine only)                   | Yes (once) |
| 12. Clean up                     | `cdk destroy`                                                       | Yes        |

Tasks 3 to 7 work offline, so you can write and check the code before you sign in. Stuck? Each task has a **Show solution** button.

Your code is saved in `workspace/00-console-to-code/<language>/` (git ignores it). **Start again** resets it to the starter project.

## Before you start

- Everything in the repo's [Before you start](../../README.md#before-you-start) list.
- An AWS account you can experiment in. A sandbox account in an AWS Organization is ideal; avoid production.
- A profile for it, preferably IAM Identity Center (SSO): `aws configure sso`, then `aws sso login --profile <name>`.
- For task 11 only: a fork of this repo on GitHub.

## Run it

From the repo root:

```bash
./start.sh --profile <your-profile> --region <your-region>
```

Open **Lesson 0** on the home page, choose a language and start with task 1.

## Cost and clean-up

Lambda and function URL requests in this lesson fall well inside the AWS free tier. The log group keeps logs for one week. Task 12 deletes the stack, the function URL and the log group. The `CDKToolkit` bootstrap stack stays because every lesson uses it. If you deployed the GitHub deploy role, it stays too: delete the `GitHubDeployRole` stack from the CloudFormation console when you no longer need it.

The function URL is public while the stack exists, as in the AWS tutorial. Do the clean-up task when you finish.

## Next

Every later lesson reuses the habits from this one: an environment-agnostic stack, assertion tests, cdk-nag, a lab check and clean-up.
