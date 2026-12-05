## Bonus: a GitHub deploy role with OIDC

So far you've deployed from your laptop. To deploy from GitHub Actions, the old way was to store an IAM user's access keys as a repository secret: long-lived keys that can leak. The better way is **OpenID Connect (OIDC)**: GitHub gives each workflow run a short-lived token, and AWS swaps it for temporary credentials on a role that trusts *only your repository*.

This optional task adds a second stack that creates that role. It's tagged **Your machine** because it changes IAM trust, so it never runs in CI.

::: python
1. Create the file from the terminal with `touch hello_cdk/github_deploy_role_stack.py` in the `hello-cdk` folder (in PowerShell, `New-Item hello_cdk/github_deploy_role_stack.py`). It appears in the explorer: click it to open it. Write it yourself, or press **Show solution** to see it in full. It defines `GitHubDeployRoleStack` with:
   - an `iam.OidcProviderNative` for `https://token.actions.githubusercontent.com` with client ID `sts.amazonaws.com`;
   - an `iam.Role` assumed by `iam.WebIdentityPrincipal(provider.oidc_provider_arn, conditions=...)`, where the conditions require `token.actions.githubusercontent.com:aud` to be `sts.amazonaws.com` and `token.actions.githubusercontent.com:sub` to be `repo:<owner>/<repo>:environment:aws-sandbox`;
   - one policy statement allowing `sts:AssumeRole` on `arn:{partition}:iam::{account}:role/cdk-hnb659fds-*-{account}-{region}` (the bootstrap roles), acknowledged for `AwsSolutions-IAM5` with a reason;
   - a `CfnOutput` called `DeployRoleArn`.
2. In `app.py`, import it, set `GITHUB_REPOSITORY = "<your-github-name>/aws-cdk-labs"` (your fork) and add `GitHubDeployRoleStack(app, "GitHubDeployRole", repository=GITHUB_REPOSITORY, environment="aws-sandbox")`.
:::
::: typescript
1. Create the file from the terminal with `touch lib/github-deploy-role-stack.ts` in the `hello-cdk` folder (in PowerShell, `New-Item lib/github-deploy-role-stack.ts`). It appears in the explorer: click it to open it. Write it yourself, or press **Show solution** to see it in full. It exports `GitHubDeployRoleStack` with:
   - an `iam.OidcProviderNative` for `https://token.actions.githubusercontent.com` with client ID `sts.amazonaws.com`;
   - an `iam.Role` assumed by `new iam.WebIdentityPrincipal(provider.oidcProviderArn, {...})`, where the conditions require `token.actions.githubusercontent.com:aud` to be `sts.amazonaws.com` and `token.actions.githubusercontent.com:sub` to be `repo:<owner>/<repo>:environment:aws-sandbox`;
   - one policy statement allowing `sts:AssumeRole` on `` `arn:${this.partition}:iam::${this.account}:role/cdk-hnb659fds-*-${this.account}-${this.region}` `` (the bootstrap roles), acknowledged for `AwsSolutions-IAM5` with a reason;
   - a `CfnOutput` called `DeployRoleArn`.
2. In `bin/hello-cdk.ts`, import it, set `GITHUB_REPOSITORY = "<your-github-name>/aws-cdk-labs"` (your fork) and add `new GitHubDeployRoleStack(app, "GitHubDeployRole", { repository: GITHUB_REPOSITORY, environment: "aws-sandbox" })`.
:::

If your account already has a GitHub OIDC provider, use `iam.OidcProviderNative.from_oidc_provider_arn` / `fromOidcProviderArn` with its ARN instead of creating a new one.

Run `cdk synth GitHubDeployRole` to check cdk-nag is happy, then `cdk deploy GitHubDeployRole` and approve the IAM changes. Then press **Check**. Afterwards, in your fork on GitHub: create an environment called `aws-sandbox`, give it the variables `AWS_DEPLOY_ROLE_ARN` (the output) and `AWS_REGION`, and run the **lab-check** workflow from the Actions tab.
