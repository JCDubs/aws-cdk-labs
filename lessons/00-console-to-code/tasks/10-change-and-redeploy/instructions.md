## Change it, diff it, ship it

The last step of the tutorial: change the message, preview the change, and deploy it.

1. In your stack, change the message in the inline code from `Hello World!` to `Hello CDK!`.
2. Press **Preview changes (cdk diff)**. It compares your code with what's deployed and shows exactly one change: the function's code. Get used to reading diffs before every deploy; in CI they go on the pull request.
3. Press **Deploy (cdk deploy)**. CloudFormation updates the function in place.

Then press **Check**: it confirms your code *and* calls the live URL again.
