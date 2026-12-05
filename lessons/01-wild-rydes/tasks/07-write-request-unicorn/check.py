import json

from labkit.checks import fail, run


@run
def check(ctx):
    handler = "lambda/request_unicorn.py" if ctx.language == "python" else "lambda/request-unicorn.ts"
    if not ctx.read(handler).strip():
        fail(f"There's no {handler} yet. Create it in the wild-rydes folder and write the handler.")
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    tables = app.resources("AWS::DynamoDB::GlobalTable", stack=stack)
    table_id = next(iter(tables), None)
    functions = {
        fid: f
        for fid, f in app.resources("AWS::Lambda::Function", stack=stack).items()
        if "TABLE_NAME" in f["Properties"].get("Environment", {}).get("Variables", {})
    }
    if not functions:
        fail("There's no function with a TABLE_NAME environment variable yet. Add RequestUnicorn, as shown.")
    fn = next(iter(functions.values()))["Properties"]
    variables = fn["Environment"]["Variables"]
    if not table_id or table_id not in json.dumps(variables["TABLE_NAME"]):
        fail("Set TABLE_NAME to the table's name (rides.table_name / rides.tableName), not a hard-coded string.")
    if "ALLOWED_ORIGIN" not in variables:
        fail("Pass the website's address to the function as ALLOWED_ORIGIN, for its CORS header.")
    family = "python" if ctx.language == "python" else "nodejs"
    if not str(fn.get("Runtime", "")).startswith(family):
        fail(f"Use a {family} runtime for RequestUnicorn.")
    if "LogGroup" not in json.dumps(fn.get("LoggingConfig", {})):
        fail("Give RequestUnicorn its own log group (log_group / logGroup), as in lesson 0.")
    role_ref = json.dumps(fn.get("Role", ""))
    role_id = next((rid for rid in app.resources("AWS::IAM::Role", stack=stack) if rid in role_ref), None)
    if not role_id:
        fail("Give RequestUnicorn its own iam.Role, as in lesson 0.")
    role = app.resources("AWS::IAM::Role", stack=stack)[role_id]["Properties"]
    if role.get("ManagedPolicyArns"):
        fail("RequestUnicorn's role still uses a managed policy. Use your own role with log_group.grant_write instead.")
    actions = set()
    for policy in app.resources("AWS::IAM::Policy", stack=stack).values():
        if role_id not in json.dumps(policy["Properties"].get("Roles", [])):
            continue
        for statement in policy["Properties"]["PolicyDocument"]["Statement"]:
            found = statement["Action"]
            actions.update([found] if isinstance(found, str) else found)
    dynamo = sorted(a for a in actions if a.startswith("dynamodb:"))
    if dynamo != ["dynamodb:PutItem"]:
        fail(
            f'RequestUnicorn\'s role allows {", ".join(dynamo) or "no DynamoDB actions"}. It only needs dynamodb:PutItem on the table: use rides.grant(role, "dynamodb:PutItem").'
        )
    ctx.learner_synthesised(stack)
    return "RequestUnicorn is ready, and it can put items in the Rides table and do nothing else there."
