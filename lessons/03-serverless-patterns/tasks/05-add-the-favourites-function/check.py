import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    functions = app.resources("AWS::Lambda::Function", stack=stack)
    if not functions:
        fail(
            "There's no Lambda function in your stack yet. Add the favourites function with new_function / newFunction."
        )
    function_id, function = next(iter(functions.items()))
    props = function["Properties"]
    family = "python" if ctx.language == "python" else "nodejs"
    if not props.get("Runtime", "").startswith(family):
        fail(
            f"The function's runtime is {props.get('Runtime') or 'missing'}. Use the {family} runtime from the instructions."
        )
    if props.get("Timeout") != 10:
        fail("Give the function a 10-second timeout: the queue in task 7 works out its own timeout from it.")
    table_id = next(iter(app.resources("AWS::DynamoDB::GlobalTable", stack=stack)), None)
    if props.get("Environment", {}).get("Variables", {}).get("TABLE_NAME") != {"Ref": table_id}:
        fail("Pass the table's name to the function: environment TABLE_NAME set to the table's name.")
    if ctx.language == "python" and "AWSLambdaPowertoolsPythonV3" not in json.dumps(props.get("Layers", [])):
        fail("Add the Powertools layer to the function (layers=[self.powertools]), or the handler can't import it.")
    for role_id, role in app.resources("AWS::IAM::Role", stack=stack).items():
        if role["Properties"].get("ManagedPolicyArns"):
            fail(
                f"The role {role_id} uses a managed policy. Give the function its own role, as new_function / newFunction does."
            )
    if not app.resources("AWS::Logs::LogGroup", stack=stack):
        fail("Give the function its own log group, kept for one week, in new_function / newFunction.")
    policies = json.dumps(app.resources("AWS::IAM::Policy", stack=stack))
    if "dynamodb:PutItem" not in policies or table_id not in policies:
        fail(
            "The function can't write to the table yet. Call grant_write_data / grantWriteData in new_function / newFunction."
        )
    ctx.learner_synthesised(stack)
    return f"{function_id} has its own role and log group, and may write to the table."
