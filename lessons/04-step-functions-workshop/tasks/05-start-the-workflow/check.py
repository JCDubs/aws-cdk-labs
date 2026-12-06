from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("OrderWorkflow")
    machines = app.state_machines(stack)
    if not machines:
        fail("There's no state machine in your stack yet. Add the sfn.StateMachine from the instructions.")
    definition = next(iter(machines.values()))
    if definition.get("QueryLanguage") != "JSONata":
        fail("Set query_language / queryLanguage to sfn.QueryLanguage.JSONATA on the state machine.")
    states = definition.get("States", {})
    receive = states.get("ReceiveOrder", {})
    if definition.get("StartAt") != "ReceiveOrder" or receive.get("Type") != "Pass":
        fail("The workflow should start with a Pass state called ReceiveOrder.")
    missing = {"orderId", "items", "total"} - set(receive.get("Assign", {}))
    if missing:
        fail(
            f"ReceiveOrder should assign the variables orderId, items and total. It's missing: {', '.join(sorted(missing))}."
        )
    save = states.get("SaveOrder", {})
    if receive.get("Next") != "SaveOrder" or not save.get("Resource", "").endswith(":states:::dynamodb:putItem"):
        fail("After ReceiveOrder, add a DynamoPutItem task called SaveOrder.")
    item = save.get("Arguments", {}).get("Item", {})
    if item.get("status") != {"S": "RECEIVED"} or "total" not in item:
        fail("SaveOrder should write the orderId, a status of RECEIVED and the total.")
    outputs = app.template(stack).get("Outputs", {})
    if not {"StateMachineArn", "TableName"} <= set(outputs):
        fail("Add the two CfnOutputs, StateMachineArn and TableName: the lab check needs them.")
    ctx.learner_synthesised(stack)
    return "Your workflow receives an order and saves it to DynamoDB, with no Lambda function in between."
