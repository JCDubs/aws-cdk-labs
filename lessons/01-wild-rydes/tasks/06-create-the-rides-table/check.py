from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    tables = app.resources("AWS::DynamoDB::GlobalTable", stack=stack) or app.resources(
        "AWS::DynamoDB::Table", stack=stack
    )
    if not tables:
        fail("There's no DynamoDB table yet. Add a dynamodb.TableV2 called Rides.")
    table = next(iter(tables.values()))
    props = table["Properties"]
    keys = {k["AttributeName"]: k["KeyType"] for k in props.get("KeySchema", [])}
    if keys != {"RideId": "HASH"}:
        fail("Give the table a partition key called RideId, of type STRING, and no sort key.")
    types = {a["AttributeName"]: a["AttributeType"] for a in props.get("AttributeDefinitions", [])}
    if types.get("RideId") != "S":
        fail("RideId should be a STRING attribute.")
    replicas = props.get("Replicas", [props])
    if not all(r.get("PointInTimeRecoverySpecification", {}).get("PointInTimeRecoveryEnabled") for r in replicas):
        fail(
            "Turn on point-in-time recovery (point_in_time_recovery_specification / pointInTimeRecoverySpecification). It fixes AwsSolutions-DDB3."
        )
    if table.get("DeletionPolicy") != "Delete":
        fail("Give the table removal_policy / removalPolicy RemovalPolicy.DESTROY, so clean-up removes it.")
    ctx.learner_synthesised(stack)
    return "The Rides table is ready, keyed by RideId, with point-in-time recovery."
