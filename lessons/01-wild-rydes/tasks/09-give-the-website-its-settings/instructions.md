## Give the website its settings

The page needs four values: the Region, the user pool ID, the app client ID and the API's URL. In the workshop you copy the invoke URL from the console and paste it into `config.js` by hand, then push the change. That breaks the moment you deploy to another account or recreate the API.

None of these values exist until CloudFormation creates the resources, so you can't write them into a file when you synthesise. `Source.json_data` / `Source.jsonData` solves that: it writes a JSON file into the bucket **during the deploy**, after the values are known.

Find the `BucketDeployment` and replace its `sources` with:

::: python
```python
            sources=[
                s3deploy.Source.asset("frontend"),
                s3deploy.Source.json_data(
                    "config.json",
                    {
                        "cognito": {
                            "region": self.region,
                            "userPoolId": user_pool.user_pool_id,
                            "userPoolClientId": client.user_pool_client_id,
                        },
                        "api": {"invokeUrl": api.url},
                    },
                ),
            ],
```

Since the deployment now uses `user_pool`, `client` and `api`, it must come after them in the stack: move the whole `BucketDeployment` block, with its acknowledgement, to the end of `__init__` if it isn't there already. Change its comment to `# Copy the website, and the settings it needs, into the bucket`.
:::
::: typescript
```typescript
      sources: [
        s3deploy.Source.asset("frontend"),
        s3deploy.Source.jsonData("config.json", {
          cognito: {
            region: this.region,
            userPoolId: userPool.userPoolId,
            userPoolClientId: client.userPoolClientId,
          },
          api: { invokeUrl: api.url },
        }),
      ],
```

Since the deployment now uses `userPool`, `client` and `api`, it must come after them in the constructor: move the whole `BucketDeployment` block, with its acknowledgement, to the end if it isn't there already. Change its comment to `// Copy the website, and the settings it needs, into the bucket`.
:::

How it works:

- Each value is a **token**. When you synthesise, the CDK replaces them with markers and records what each marker stands for (in the template, the custom resource's `SourceMarkers` refer to your user pool, client and API).
- When CloudFormation runs the deployment, it has the real values, and the CDK's deployment function swaps them into `config.json` before uploading it.
- `api.url` ends with `/`, so the page calls `${invokeUrl}ride`.
- Because the deployment depends on those resources, CloudFormation creates them first, and a change to any of them rewrites `config.json` on the next deploy.

Run `cdk synth`, then press **Check**. If you're curious, search the template in `cdk.out/WildRydes-{Language}.template.json` for `SourceMarkers`.
