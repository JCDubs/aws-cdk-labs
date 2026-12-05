## Change it, diff it, ship it

The last step of the tutorial: change the message, preview the change, and deploy it.

1. In your stack, change the message in the inline code from `Hello World!` to `Hello CDK!`.
2. Run `cdk diff HelloCdk-{Language}`. It compares your code with what's deployed and shows exactly one change: the function's code. Get used to reading diffs before every deploy; in CI they go on the pull request.
3. Run `cdk deploy HelloCdk-{Language}`. This time there are no IAM changes, so it doesn't ask; CloudFormation updates the function in place.
4. Call the URL again with `curl` (Up arrow finds your last one).

Then press **Check**: it confirms your code *and* calls the live URL again.
