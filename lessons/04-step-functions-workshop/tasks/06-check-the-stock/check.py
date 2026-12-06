from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("OrderWorkflow")
    machines = app.state_machines(stack)
    if not machines:
        fail("There's no state machine in your stack. Finish task 5 first.")
    states = next(iter(machines.values())).get("States", {})
    check_stock = states.get("CheckStock", {})
    if check_stock.get("Type") != "Map":
        fail("Add a Map state called CheckStock after SaveOrder.")
    if states.get("SaveOrder", {}).get("Next") != "CheckStock":
        fail("Chain CheckStock after SaveOrder with .next(check_stock) / .next(checkStock).")
    if "$items" not in str(check_stock.get("Items", "")):
        fail("The Map should loop over the order's items: items=ProvideItems.jsonata('{% $items %}').")
    inner = check_stock.get("ItemProcessor", {}).get("States", {})
    tasks = [state for state in inner.values() if ":states:::lambda:invoke" in state.get("Resource", "")]
    if not tasks:
        fail("Inside the Map, add a LambdaInvoke task, CheckItem, that calls the stock function.")
    retries = [r for r in tasks[0].get("Retry", []) if "StockServiceUnavailable" in r.get("ErrorEquals", [])]
    if not retries:
        fail("CheckItem should retry StockServiceUnavailable errors: add_retry / addRetry with that error.")
    retry = retries[0]
    if retry.get("MaxAttempts") != 3 or retry.get("BackoffRate") != 2 or retry.get("JitterStrategy") != "FULL":
        fail("Retry as the tutorial does: 3 attempts, a backoff rate of 2 and FULL jitter.")
    catches = check_stock.get("Catch", [])
    names = [catch.get("ErrorEquals") for catch in catches]
    if ["OutOfStock"] not in names:
        fail("CheckStock should catch OutOfStock and go to RejectOrder.")
    if ["States.ALL"] not in names:
        fail("CheckStock should also catch everything else (States.ALL) and go to a Fail state.")
    if names.index(["OutOfStock"]) > names.index(["States.ALL"]):
        fail("Add the OutOfStock catch before the States.ALL one: Step Functions uses the first catch that matches.")
    out_of_stock = catches[names.index(["OutOfStock"])]
    reject = states.get(out_of_stock.get("Next"), {})
    if not reject.get("Resource", "").endswith(":states:::dynamodb:updateItem"):
        fail("Out-of-stock orders should go to RejectOrder, a DynamoUpdateItem task.")
    if "reason" not in out_of_stock.get("Assign", {}):
        fail("Set the reason variable in the OutOfStock catch: assign={'reason': 'OutOfStock'}.")
    if states.get(catches[names.index(["States.ALL"])].get("Next"), {}).get("Type") != "Fail":
        fail("Everything else should go to OrderFailed, a Fail state.")
    ctx.learner_synthesised(stack)
    return "Your workflow checks each item's stock, retries a stock service that's down, and catches the rest."
