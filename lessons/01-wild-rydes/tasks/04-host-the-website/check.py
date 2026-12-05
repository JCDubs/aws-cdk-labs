from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    buckets = app.resources("AWS::S3::Bucket", stack=stack)
    if not buckets:
        fail("There's no S3 bucket yet. Add an s3.Bucket for the website to your stack.")
    bucket_id, bucket = next(iter(buckets.items()))
    block = bucket["Properties"].get("PublicAccessBlockConfiguration", {})
    if not all(
        block.get(k) for k in ("BlockPublicAcls", "BlockPublicPolicy", "IgnorePublicAcls", "RestrictPublicBuckets")
    ):
        fail("Block all public access to the bucket (BlockPublicAccess.BLOCK_ALL): only CloudFront should read it.")
    if bucket.get("DeletionPolicy") != "Delete":
        fail(
            "Give the bucket RemovalPolicy.DESTROY and auto_delete_objects / autoDeleteObjects, so clean-up removes it."
        )
    distributions = app.resources("AWS::CloudFront::Distribution", stack=stack)
    if not distributions:
        fail("There's no CloudFront distribution yet. Add a cloudfront.Distribution in front of the bucket.")
    config = next(iter(distributions.values()))["Properties"]["DistributionConfig"]
    if config.get("DefaultRootObject") != "index.html":
        fail('Set default_root_object / defaultRootObject to "index.html", so the site\'s address shows the page.')
    if not any(o.get("OriginAccessControlId") for o in config.get("Origins", [])):
        fail(
            "Use origins.S3BucketOrigin.with_origin_access_control / withOriginAccessControl, so CloudFront can read the private bucket."
        )
    deployments = app.resources("Custom::CDKBucketDeployment", stack=stack)
    if not deployments:
        fail(
            'Nothing copies the page into the bucket yet. Add an s3deploy.BucketDeployment with Source.asset("frontend").'
        )
    deployment = next(iter(deployments.values()))["Properties"]
    if bucket_id not in str(deployment.get("DestinationBucketName")):
        fail("Point the BucketDeployment's destination_bucket / destinationBucket at your website bucket.")
    if "DistributionId" not in deployment:
        fail("Pass the distribution to the BucketDeployment, so a new deploy clears CloudFront's cache.")
    outputs = app.template(stack).get("Outputs", {})
    if "WebsiteUrl" not in outputs:
        fail("Add a CfnOutput called WebsiteUrl with the distribution's https:// address.")
    ctx.learner_synthesised(stack)
    return "Your site has a home: a private bucket, served over HTTPS by CloudFront."
