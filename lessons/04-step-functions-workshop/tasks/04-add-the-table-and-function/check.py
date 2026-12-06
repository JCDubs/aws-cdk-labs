from labkit.checks import fail, run

RUNTIMES = {"python": "python3.14", "typescript": "nodejs24.x"}


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("OrderWorkflow")
    tables = app.resources("AWS::DynamoDB::GlobalTable", stack=stack)
    if not tables:
        fail("There's no table in your stack yet. Add a dynamodb.TableV2 called OrdersTable.")
    table = next(iter(tables.values()))
    if table["Properties"].get("KeySchema") != [{"AttributeName": "orderId", "KeyType": "HASH"}]:
        fail("Key the table on `orderId`, a string, and nothing else.")
    if table.get("DeletionPolicy") != "Delete":
        fail("Give the table removal_policy / removalPolicy RemovalPolicy.DESTROY, so clean-up deletes it.")
    functions = app.resources("AWS::Lambda::Function", stack=stack)
    if not functions:
        fail("There's no Lambda function in your stack yet. Add the CheckStockFunction from the instructions.")
    runtime = RUNTIMES[ctx.language]
    if not any(function["Properties"].get("Runtime") == runtime for function in functions.values()):
        fail(f"Give the function the newest generally available runtime: {runtime}.")
    ctx.learner_synthesised(stack)
    return "Your stack has the orders table and the stock function."
