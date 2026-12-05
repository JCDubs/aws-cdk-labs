## Bootstrap your account

Before the CDK can deploy into an account and Region, it needs a few resources there: an S3 bucket and an ECR repository for assets, and some IAM roles it deploys with. Creating them is called **bootstrapping**, and you do it once per account and Region.

Your terminal is still in your `hello-cdk` folder from the last task, which is fine: bootstrapping is about the account, not the project. In the terminal, type:

```bash
cdk bootstrap
```

The CDK works out your account and Region from your credentials and creates a CloudFormation stack called `CDKToolkit`. Watch the progress as CloudFormation creates each resource. If your account is already bootstrapped, it just says there are no changes.

> **Why this matters later:** in the optional GitHub task, the CI role only gets permission to *assume these bootstrap roles*. They do the deploying, so CI never needs broad permissions of its own.

When it finishes and you see `Environment ... bootstrapped`, press **Check**.
