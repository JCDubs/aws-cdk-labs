## Deploy Wild Rydes

Tested and checked: time to ship it. First, preview what will be created:

```bash
cdk diff WildRydes-{Language}
```

It lists about thirty resources: the bucket and its policy, the distribution and its origin access control, the user pool and client, the table, the function and its role, the API's resources, methods and stage, and the CDK's helper functions for the deployment and the bucket's auto-delete. The workshop creates each of these by hand.

Then deploy:

```bash
cdk deploy WildRydes-{Language}
```

Before it changes anything, `cdk deploy` lists the IAM changes (the roles, their permissions and the bucket policy that lets CloudFront in) and asks `Do you wish to deploy these changes (y/n)?`. Read them, then type `y` and press Enter.

It takes several minutes, most of it waiting for the CloudFront distribution. When it's done, the **Outputs** show:

- **WebsiteUrl:** your site's `https://...cloudfront.net` address;
- **WildRydesApiEndpoint...:** the API's invoke URL, which the `RestApi` construct adds by itself.

Press **Check**.
