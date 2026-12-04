from labkit.checks import describe_stack, fail, identity, run


@run
def check(ctx):
    app = ctx.synth()
    template = app.template("GitHubDeployRole")
    roles = [r for r in template["Resources"].values() if r["Type"] == "AWS::IAM::Role"]
    trust = str(roles[0]["Properties"].get("AssumeRolePolicyDocument")) if roles else ""
    if "token.actions.githubusercontent.com:sub" not in trust:
        fail(
            "The deploy role should trust GitHub's OIDC tokens, with a condition on token.actions.githubusercontent.com:sub."
        )
    if "your-github-name" in trust:
        fail("Set GITHUB_REPOSITORY in your app file to your own fork, for example octocat/aws-cdk-labs.")
    if ":environment:aws-sandbox" not in trust:
        fail(
            "Limit the role to the aws-sandbox environment: the sub condition should end with :environment:aws-sandbox."
        )
    identity()
    stack = describe_stack("GitHubDeployRole")
    if not stack or not stack["StackStatus"].endswith("_COMPLETE") or "ROLLBACK" in stack["StackStatus"]:
        fail("The GitHubDeployRole stack isn't deployed yet. Press Deploy the role.")
    return "Your GitHub deploy role is ready. Add its ARN to your fork's aws-sandbox environment."
