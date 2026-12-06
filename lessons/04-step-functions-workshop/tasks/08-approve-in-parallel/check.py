from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("OrderWorkflow")
    machines = app.state_machines(stack)
    if not machines:
        fail("There's no state machine in your stack. Finish task 5 first.")
    states = next(iter(machines.values())).get("States", {})
    approve = states.get("ApproveOrder", {})
    if approve.get("Type") != "Parallel":
        fail("Turn ApproveOrder into a Parallel state, with sfn.Parallel.jsonata, as the instructions show.")
    branches = approve.get("Branches", [])
    resources = [state.get("Resource", "") for branch in branches for state in branch.get("States", {}).values()]
    if len(branches) != 2:
        fail(f"ApproveOrder should have two branches, but it has {len(branches)}. Add each with .branch(...).")
    if not any(r.endswith(":states:::dynamodb:updateItem") for r in resources):
        fail("One branch should record the approval: RecordApproval, a DynamoUpdateItem task.")
    if not any(r.endswith(":states:::events:putEvents") for r in resources):
        fail("The other branch should announce it: AnnounceApproval, an EventBridgePutEvents task.")
    if approve.get("Output", {}).get("status") != "APPROVED":
        fail('Give ApproveOrder the outputs {"orderId": ..., "status": "APPROVED"}, so the execution ends with them.')
    if states.get("NeedsApproval", {}).get("Default") != "ApproveOrder":
        fail("Small orders should still go to ApproveOrder. Keep approve_order / approveOrder in both Choice states.")
    ctx.learner_synthesised(stack)
    return "Approved orders are recorded and announced at the same time, in two branches of a Parallel state."
