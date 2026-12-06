import json

from labkit.checks import fail, run

ACTIONS = ("dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:DeleteItem", "dynamodb:Scan")


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("ItemsApi")
    functions = app.resources("AWS::Lambda::Function", stack=stack)
    if not functions:
        fail("There's no Lambda function in your stack yet. Add it after the table.")
    if len(functions) > 1:
        fail(f"Your stack has {len(functions)} Lambda functions; one handles every route in this lesson.")
    props = next(iter(functions.values()))["Properties"]
    family = "python" if ctx.language == "python" else "nodejs"
    if not props.get("Runtime", "").startswith(family):
        fail(
            f"The function's runtime is {props.get('Runtime') or 'missing'}. Use the {family} runtime from the instructions."
        )
    table_id = next(iter(app.resources("AWS::DynamoDB::GlobalTable", stack=stack)), None)
    if not table_id:
        fail("Your table has gone. Keep the TableV2 from task 3.")
    variables = props.get("Environment", {}).get("Variables", {})
    if variables.get("TABLE_NAME") != {"Ref": table_id}:
        fail("Pass the table's name to the function: environment TABLE_NAME set to table.table_name / table.tableName.")
    if ctx.language == "python" and "AWSLambdaPowertoolsPythonV3" not in json.dumps(props.get("Layers", [])):
        fail(
            "Add the Powertools layer to the function (layers=[powertools]), or the handler can't import it in Lambda."
        )
    if props.get("TracingConfig", {}).get("Mode") != "Active":
        fail(
            "Turn on active tracing for the function: tracing=lambda_.Tracing.ACTIVE / tracing: lambda.Tracing.ACTIVE."
        )
    policies = json.dumps(app.resources("AWS::IAM::Policy", stack=stack))
    missing = [action for action in ACTIONS if action not in policies]
    if missing or table_id not in policies:
        fail("The function can't use the table yet. Call table.grant_read_write_data / grantReadWriteData with it.")
    ctx.learner_synthesised(stack)
    return "Your function knows the table's name and may read and write its items."
