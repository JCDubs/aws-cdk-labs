## Meet the lab

This lesson rebuilds the core of [The AWS Step Functions Workshop](https://catalog.workshops.aws/stepfunctions/en-US) and two tutorials from the Step Functions Developer Guide, in code. Have them open in other tabs:

- [Handling error conditions](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-handling-error-conditions.html): a Lambda function throws a custom error, and the state machine retries it, then catches it.
- [Deploying a workflow that waits for human approval](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html): the workflow sends an email with a **task token** and pauses until someone approves or rejects.

### What Step Functions is

A **state machine** is a workflow: a set of **states**, and the rules for moving between them. Step Functions runs it for you, remembers where each run (an **execution**) has got to, and shows every step in the console. You don't write the glue code that calls one service, waits, retries and calls the next.

The workshop teaches the main kinds of state. You'll use most of them:

| State      | What it does                                                  | In this lesson                              |
| ---------- | ------------------------------------------------------------- | ------------------------------------------- |
| **Pass**   | Passes its input on, and can set variables                    | `ReceiveOrder`                              |
| **Task**   | Does one piece of work: calls Lambda, or any AWS API directly | `SaveOrder`, `CheckItem`, `WaitForApproval` |
| **Map**    | Runs the same steps for each item in a list                   | `CheckStock`                                |
| **Choice** | Picks the next state from a condition                         | `NeedsApproval`, `IsApproved`               |
| **Fail**   | Ends the execution with an error                              | `OrderFailed`                               |

### What you'll build

An order workflow. An order arrives as JSON:

```json
{ "orderId": "order-1", "items": [{ "sku": "WIDGET", "quantity": 2, "price": 10 }] }
```

1. **ReceiveOrder** works out the total and keeps it in a variable.
2. **SaveOrder** writes the order to DynamoDB, with no Lambda function in between.
3. **CheckStock** asks a stock function about each item. When the stock service is down, it retries; when an item is out of stock, it rejects the order.
4. **NeedsApproval** sends orders over 100 to a person. **WaitForApproval** emails them a task token and waits, for up to an hour, until they answer.
5. **ApproveOrder** or **RejectOrder** records the outcome in DynamoDB.

The tutorials' results are all here: a custom error retried with backoff and then caught, and a workflow paused until a person answers.

### Where this lesson differs from the workshop

- **Code, not the designer.** The workshop builds workflows in Workflow Studio and pastes Amazon States Language (ASL) JSON. You'll write the workflow in Python or TypeScript, and the CDK writes the ASL. Your editor checks names and types as you go.
- **JSONata.** Step Functions has two ways to work with data: the older JSONPath (`$.orderId`, `ResultPath`) and **JSONata** (`{% $states.input.orderId %}`). JSONata is the newer of the two: shorter, with functions for sums, strings and dates, and it works hand in hand with variables. You'll use it throughout.
- **Least privilege.** The tutorials create roles in the console. The CDK writes one for the state machine that can only touch your table, your function and your topic.
- **Approval by command.** The tutorial's email has Approve and Reject links, served by API Gateway and a second Lambda function. Your email holds the task token, and you answer with one AWS CLI command: the same `SendTaskSuccess` call, without the extra stack.
- **Proof.** Assertion tests on the definition, cdk-nag, a lab check that runs three orders, and tests of single states with the **TestState** API.

You'll need [lesson 0](../00-console-to-code/README.md) done first, and [lesson 2](../02-serverless-api-without-sam/README.md) helps: it explains Lambda functions, log groups and grants in the CDK, which this lesson uses without much explanation.

Press **Check** to start.
