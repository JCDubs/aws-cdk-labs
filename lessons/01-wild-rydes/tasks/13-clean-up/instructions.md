## Clean up

Delete the stack, so nothing keeps running or costing money:

```bash
cdk destroy WildRydes-{Language}
```

It asks `Are you sure you want to delete: WildRydes-{Language} (y/n)?`. Type `y` and press Enter. It takes several minutes, because CloudFront has to disable the distribution before deleting it.

You gave every resource that holds data `RemovalPolicy.DESTROY`, so all of it goes:

- the **bucket**, emptied first by the CDK's auto-delete function;
- the **user pool** and every rider in it (the CDK would keep it by default);
- the **Rides table** and its rides (also kept by default);
- both **log groups**.

What stays behind:

- a log group called `/aws/lambda/WildRydes-{Language}-CustomS3AutoDeleteObjects...`, created by Lambda when the auto-delete function ran, not by your stack. Delete it in the CloudWatch console if you like;
- the **CDKToolkit** bootstrap stack from lesson 0, which every lesson uses.

Press **Check** once the destroy has finished.

### Well done

You've rebuilt the whole Wild Rydes workshop, hosting, sign-up, backend and API, in one stack you can test, review, deploy and remove with a command each. The same patterns (private bucket behind CloudFront, Cognito authorizer, least-privilege grants, settings passed by token) come back in later lessons.
