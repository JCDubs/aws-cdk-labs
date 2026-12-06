## Clean up

Delete the stack, so nothing keeps costing money.

If an order is still waiting for approval, stop it first: open it in the Step Functions console and choose **Stop execution**. Then, in the terminal:

```bash
cdk destroy OrderWorkflow-{Language}
```

It asks `Are you sure you want to delete: OrderWorkflow-{Language} (y/n)?`. Type `y` and press Enter.

That one command removes the state machine, the function, both roles, the topic and its email subscription, the table and both log groups. The table and log groups go because you gave them `RemovalPolicy.DESTROY`; without it, CloudFormation would keep them, and their data, after the stack had gone.

What stays behind: the **CDKToolkit** bootstrap stack from lesson 0, which every lesson uses.

Press **Check** once the destroy has finished.

### Well done

You've built the workshop's workflow in code: a direct DynamoDB integration, a Map that retries what might pass and catches what won't, a pause for a person's approval with a task token, a Parallel state that records and announces at once, and JSONata variables throughout. You've tested its definition on every change, and its states in Step Functions itself, with mocks. And you've removed it all with one command.
