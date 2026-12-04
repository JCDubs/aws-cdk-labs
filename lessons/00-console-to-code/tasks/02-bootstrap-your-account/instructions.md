## Bootstrap your account

Before the CDK can deploy into an account and Region, it needs a few resources there: an S3 bucket and an ECR repository for assets, and some IAM roles it deploys with. Creating them is called **bootstrapping**, and you do it once per account and Region.

Press **Bootstrap (cdk bootstrap)** below. The output appears in the console under the editor. It creates a CloudFormation stack called `CDKToolkit`. If your account is already bootstrapped, it just says there are no changes.

> **Why this matters later:** in the optional GitHub task, the CI role only gets permission to *assume these bootstrap roles*. They do the deploying, so CI never needs broad permissions of its own.

When it finishes, press **Check**.
