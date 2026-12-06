from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    tables = app.resources("AWS::DynamoDB::GlobalTable", stack=stack)
    if not tables:
        fail("There's no table in your stack yet. Add a dynamodb.TableV2 in the stack's constructor.")
    table = next(iter(tables.values()))
    keys = {k["AttributeName"]: k["KeyType"] for k in table["Properties"].get("KeySchema", [])}
    if keys != {"userId": "HASH", "itemId": "RANGE"}:
        fail("Key the table on userId (partition key) and itemId (sort key), both strings.")
    types = {a["AttributeName"]: a["AttributeType"] for a in table["Properties"].get("AttributeDefinitions", [])}
    if types.get("userId") != "S" or types.get("itemId") != "S":
        fail("Make both keys strings: dynamodb.AttributeType.STRING.")
    if table.get("DeletionPolicy") != "Delete":
        fail("Give the table RemovalPolicy.DESTROY, so cdk destroy deletes it at the end of the lesson.")
    ctx.learner_synthesised(stack)
    return "Your table holds each user's items, keyed on userId and itemId."
