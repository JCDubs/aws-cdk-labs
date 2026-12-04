## Deploy your stack

Tested and checked: time to ship it. **Deploy (cdk deploy)** synthesises your app and asks CloudFormation to create everything in it.

On a terminal, `cdk deploy` stops to ask you to approve IAM changes. The lab can't answer prompts, so the button passes `--require-approval never`. You've already reviewed those changes (your tests and cdk-nag looked at them); in a real pipeline, the pull request review plays that role.

1. Optionally press **Preview changes (cdk diff)** first, to see what will be created.
2. Press **Deploy (cdk deploy)**. It takes a minute or two.
3. At the end, the output shows your function URL under **Outputs**.

Then press **Check**.
