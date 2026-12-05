## Host the website on S3 and CloudFront

The workshop hosts the site with the Amplify Console, connected to a CodeCommit repository. Here you use the building blocks underneath: an **S3 bucket** holds the files, **CloudFront** serves them over HTTPS, and a **`BucketDeployment`** copies your `frontend` folder into the bucket on every deploy. No Git connection, nothing to click.

::: python
Open `wild-rydes/wild_rydes/wild_rydes_stack.py` and replace the imports at the top with:

```python
from aws_cdk import Acknowledgment, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from constructs import Construct
```

Then, inside `__init__`, after `super().__init__(...)` (replace the example comments), add the bucket and the distribution:

```python
        # The website: a private bucket that only CloudFront can read
        website_bucket = s3.Bucket(
            self,
            "WebsiteBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        distribution = cloudfront.Distribution(
            self,
            "Website",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(website_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            ),
            default_root_object="index.html",
        )

        website_url = f"https://{distribution.distribution_domain_name}"
        CfnOutput(self, "WebsiteUrl", value=website_url)
```

and, below that, the deployment that copies the page into the bucket:

```python
        # Copy the website into the bucket
        deployment = s3deploy.BucketDeployment(
            self,
            "DeployWebsite",
            sources=[s3deploy.Source.asset("frontend")],
            destination_bucket=website_bucket,
            distribution=distribution,
            log_group=logs.LogGroup(
                self,
                "DeployWebsiteLogs",
                retention=logs.RetentionDays.ONE_WEEK,
                removal_policy=RemovalPolicy.DESTROY,
            ),
        )
```
:::
::: typescript
Open `wild-rydes/lib/wild-rydes-stack.ts` and replace the imports at the top with:

```typescript
import * as cdk from "aws-cdk-lib";
import * as cloudfront from "aws-cdk-lib/aws-cloudfront";
import * as origins from "aws-cdk-lib/aws-cloudfront-origins";
import * as logs from "aws-cdk-lib/aws-logs";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as s3deploy from "aws-cdk-lib/aws-s3-deployment";
import { Construct } from "constructs";
```

Then, in the constructor, after `super(scope, id, props);` (replace the example comments), add the bucket and the distribution:

```typescript
    // The website: a private bucket that only CloudFront can read
    const websiteBucket = new s3.Bucket(this, "WebsiteBucket", {
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      enforceSSL: true,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: true,
    });

    const distribution = new cloudfront.Distribution(this, "Website", {
      defaultBehavior: {
        origin: origins.S3BucketOrigin.withOriginAccessControl(websiteBucket),
        viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
      },
      defaultRootObject: "index.html",
    });

    const websiteUrl = `https://${distribution.distributionDomainName}`;
    new cdk.CfnOutput(this, "WebsiteUrl", { value: websiteUrl });
```

and, below that, the deployment that copies the page into the bucket:

```typescript
    // Copy the website into the bucket
    const deployment = new s3deploy.BucketDeployment(this, "DeployWebsite", {
      sources: [s3deploy.Source.asset("frontend")],
      destinationBucket: websiteBucket,
      distribution,
      logGroup: new logs.LogGroup(this, "DeployWebsiteLogs", {
        retention: logs.RetentionDays.ONE_WEEK,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });
```
:::

What each part does:

- **The bucket is private.** `BLOCK_ALL` means nobody can read it from the internet, and `enforce_ssl` / `enforceSSL` adds a bucket policy that refuses plain HTTP requests (cdk-nag's **S10** rule). `DESTROY` plus auto-delete lets `cdk destroy` empty and remove it: the CDK adds a small function that deletes the files first, because CloudFormation can't delete a bucket that isn't empty.
- **CloudFront is the only way in.** `S3BucketOrigin.with_origin_access_control` / `withOriginAccessControl` creates an **origin access control** and adds a bucket policy that lets this distribution, and nothing else, read the files. Visitors get HTTPS on a `*.cloudfront.net` address, and `default_root_object` / `defaultRootObject` serves `index.html` at `/`.
- **`website_url` / `websiteUrl` is a token.** The domain name doesn't exist until CloudFormation creates the distribution, so the CDK puts a placeholder in the template that CloudFormation fills in. You'll reuse this value in the next tasks.
- **`BucketDeployment` copies `frontend/`** into the bucket during the deploy, and tells CloudFront to drop its cached copies (`distribution`) so you always see the latest page. It runs as a CDK-managed Lambda function; giving it a `log_group` / `logGroup` of your own means its logs are kept for a week and removed with the stack, instead of kept for two years.

### Run cdk-nag

```bash
cdk synth
```

It **fails**, and lists findings like these:

- **AwsSolutions-S1:** the bucket has no server access logs.
- **AwsSolutions-CFR1** and **CFR2:** no geo restriction, and no AWS WAF.
- **AwsSolutions-CFR3:** no CloudFront access logs.
- **AwsSolutions-CFR4:** the distribution allows old TLS versions.
- **AwsSolutions-IAM4**, **IAM5** and **L1** on the `BucketDeployment`'s function: a managed policy, wildcard permissions, and not the newest runtime.

None of these is worth fixing for a lab site, but each needs a reason a reviewer can read. Acknowledge them on the resources they're about.

::: python
After the bucket:

```python
        Validations.of(website_bucket).acknowledge(
            Acknowledgment(
                id="AwsSolutions-S1",
                reason="Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
            )
        )
```

After the distribution:

```python
        Validations.of(distribution).acknowledge(
            Acknowledgment(id="AwsSolutions-CFR1", reason="Wild Rydes is open to riders in every country."),
            Acknowledgment(id="AwsSolutions-CFR2", reason="No AWS WAF for a lab site: it has a monthly cost."),
            Acknowledgment(
                id="AwsSolutions-CFR3",
                reason="Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
            ),
            Acknowledgment(
                id="AwsSolutions-CFR4",
                reason="The default cloudfront.net certificate can't set a minimum TLS version; a custom domain can.",
            ),
        )
```

After the deployment:

```python
        # Acknowledge the findings on the function the CDK made to copy the files
        Validations.of(deployment.handler_role.node.scope).acknowledge(
            Acknowledgment(
                id="AwsSolutions-IAM4",
                reason="The CDK's BucketDeployment function uses the AWS managed basic execution policy.",
            ),
            Acknowledgment(
                id="AwsSolutions-IAM5",
                reason="The CDK's BucketDeployment function needs wildcard S3 actions to copy and prune files.",
            ),
            Acknowledgment(id="AwsSolutions-L1", reason="The CDK chooses the BucketDeployment function's runtime."),
        )
```
:::
::: typescript
After the bucket:

```typescript
    cdk.Validations.of(websiteBucket).acknowledge({
      id: "AwsSolutions-S1",
      reason: "Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
    });
```

After the distribution:

```typescript
    cdk.Validations.of(distribution).acknowledge(
      { id: "AwsSolutions-CFR1", reason: "Wild Rydes is open to riders in every country." },
      { id: "AwsSolutions-CFR2", reason: "No AWS WAF for a lab site: it has a monthly cost." },
      {
        id: "AwsSolutions-CFR3",
        reason: "Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
      },
      {
        id: "AwsSolutions-CFR4",
        reason: "The default cloudfront.net certificate can't set a minimum TLS version; a custom domain can.",
      },
    );
```

After the deployment:

```typescript
    // Acknowledge the findings on the function the CDK made to copy the files
    cdk.Validations.of(deployment.handlerRole.node.scope!).acknowledge(
      {
        id: "AwsSolutions-IAM4",
        reason: "The CDK's BucketDeployment function uses the AWS managed basic execution policy.",
      },
      {
        id: "AwsSolutions-IAM5",
        reason: "The CDK's BucketDeployment function needs wildcard S3 actions to copy and prune files.",
      },
      { id: "AwsSolutions-L1", reason: "The CDK chooses the BucketDeployment function's runtime." },
    );
```

The `!` tells TypeScript that `node.scope` is never empty here: a role always sits inside a construct.
:::

The `BucketDeployment` function isn't yours: the CDK makes it, once per stack. `handler_role.node.scope` / `handlerRole.node.scope` is that function, so the acknowledgements land on it and nothing else.

Run `cdk synth` again. It should succeed. Press **Check**.
