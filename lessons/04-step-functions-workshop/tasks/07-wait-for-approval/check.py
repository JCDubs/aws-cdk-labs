from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("OrderWorkflow")
    if not app.resources("AWS::SNS::Topic", stack=stack):
        fail("There's no SNS topic yet. Add the ApprovalTopic from the instructions.")
    machines = app.state_machines(stack)
    if not machines:
        fail("There's no state machine in your stack. Finish task 5 first.")
    states = next(iter(machines.values())).get("States", {})
    needs = states.get("NeedsApproval", {})
    if needs.get("Type") != "Choice" or states.get("CheckStock", {}).get("Next") != "NeedsApproval":
        fail("After CheckStock, add a Choice state called NeedsApproval.")
    choices = needs.get("Choices", [])
    if not choices or "$total" not in choices[0].get("Condition", ""):
        fail("NeedsApproval should compare the $total variable: orders over 100 wait for approval.")
    wait = states.get(choices[0].get("Next"), {})
    if not wait.get("Resource", "").endswith(":states:::sns:publish.waitForTaskToken"):
        fail("Big orders should go to WaitForApproval: an SnsPublish task with IntegrationPattern.WAIT_FOR_TASK_TOKEN.")
    if "$states.context.Task.Token" not in wait.get("Arguments", {}).get("Message", ""):
        fail("Put the task token in the message: $states.context.Task.Token.")
    if wait.get("TimeoutSeconds") != 3600:
        fail("Give WaitForApproval a timeout of one hour, as the tutorial's state machine has.")
    if not any(catch.get("ErrorEquals") == ["States.Timeout"] for catch in wait.get("Catch", [])):
        fail("Catch States.Timeout on WaitForApproval, so an unanswered order is rejected.")
    approved = states.get(wait.get("Next"), {})
    if approved.get("Type") != "Choice":
        fail("After WaitForApproval, add a Choice state called IsApproved.")
    approve = states.get(needs.get("Default"), {})
    # ApproveOrder is a DynamoUpdateItem task here; task 8 turns it into a Parallel state
    if approve.get("Type") != "Parallel" and not approve.get("Resource", "").endswith(":states:::dynamodb:updateItem"):
        fail("Small orders should go straight to ApproveOrder, a DynamoUpdateItem task.")
    if approve.get("Output", {}).get("status") != "APPROVED":
        fail('ApproveOrder should set the status to APPROVED, and output {"orderId": ..., "status": "APPROVED"}.')
    ctx.learner_synthesised(stack)
    return "Small orders are approved straight away; big ones wait for a person, for up to an hour."
