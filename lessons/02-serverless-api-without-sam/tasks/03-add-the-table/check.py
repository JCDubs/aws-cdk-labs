from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("ItemsApi")
    tables = app.resources("AWS::DynamoDB::GlobalTable", stack=stack)
    if not tables:
        if app.resources("AWS::DynamoDB::Table", stack=stack):
            fail("That's a dynamodb.Table. Use dynamodb.TableV2, as the instructions show.")
        fail("There's no DynamoDB table in your stack yet. Add a dynamodb.TableV2 inside ItemsApiStack.")
    if len(tables) > 1:
        fail(f"Your stack has {len(tables)} tables; this lesson needs exactly one.")
    table = next(iter(tables.values()))
    props = table["Properties"]
    if props.get("KeySchema") != [{"AttributeName": "id", "KeyType": "HASH"}]:
        fail("The table's partition key should be `id`, and it should be the only key.")
    types = {a["AttributeName"]: a["AttributeType"] for a in props.get("AttributeDefinitions", [])}
    if types.get("id") != "S":
        fail("Make the `id` key a string: dynamodb.AttributeType.STRING.")
    if table.get("DeletionPolicy") != "Delete":
        fail("Give the table removal_policy / removalPolicy RemovalPolicy.DESTROY, so clean-up deletes it.")
    ctx.learner_synthesised(stack)
    return "Your stack has the tutorial's table, keyed on id."
