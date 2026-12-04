## Clean up

Delete the stack so the public URL disappears and nothing keeps costing money. In the terminal:

```bash
cdk destroy HelloCdk-{Language}
```

It asks `Are you sure you want to delete: HelloCdk-{Language} (y/n)?`. Type `y` and press Enter.

Because you gave the log group `RemovalPolicy.DESTROY`, it's deleted too. Without that, CloudFormation would keep it (and its logs) after the stack had gone.

What stays behind:

- the **CDKToolkit** bootstrap stack, which every lesson uses and which costs next to nothing when idle;
- the **GitHubDeployRole** stack, if you did the bonus task. Delete it from the CloudFormation console when you no longer need it.

Press **Check** once the destroy has finished.

### Well done

You've built, tested, guarded, deployed, verified, changed and destroyed a serverless app, all from code. Every later lesson builds on these habits.
