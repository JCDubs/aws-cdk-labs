from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    pools = app.resources("AWS::Cognito::UserPool", stack=stack)
    if not pools:
        fail("There's no user pool yet. Add a cognito.UserPool to your stack.")
    pool = next(iter(pools.values()))
    props = pool["Properties"]
    if props.get("UsernameAttributes") != ["email"]:
        fail("Let riders sign in with their email address: sign_in_aliases / signInAliases with email set to true.")
    if props.get("AdminCreateUserConfig", {}).get("AllowAdminCreateUserOnly", True):
        fail("Riders register themselves: set self_sign_up_enabled / selfSignUpEnabled to true.")
    if "email" not in props.get("AutoVerifiedAttributes", []):
        fail("Have Cognito email riders a verification code: auto_verify / autoVerify with email set to true.")
    policy = props.get("Policies", {}).get("PasswordPolicy", {})
    if not all(policy.get(k) for k in ("RequireLowercase", "RequireUppercase", "RequireNumbers", "RequireSymbols")):
        fail(
            "Give the pool a password policy that requires lower case, upper case, digits and symbols (fixes AwsSolutions-COG1)."
        )
    if pool.get("DeletionPolicy") != "Delete":
        fail(
            "Give the user pool removal_policy / removalPolicy RemovalPolicy.DESTROY. The CDK keeps user pools by default."
        )
    clients = app.resources("AWS::Cognito::UserPoolClient", stack=stack)
    if not clients:
        fail("There's no app client yet. Call add_client / addClient on the user pool.")
    client = next(iter(clients.values()))["Properties"]
    if client.get("GenerateSecret"):
        fail("The website can't keep a secret: don't set generate_secret / generateSecret on the app client.")
    if "ALLOW_USER_PASSWORD_AUTH" not in client.get("ExplicitAuthFlows", []):
        fail(
            "The page signs in with USER_PASSWORD_AUTH: set auth_flows / authFlows with user_password / userPassword true."
        )
    ctx.learner_synthesised(stack)
    return "Riders can sign up: a user pool with email sign-in, and an app client for the website."
