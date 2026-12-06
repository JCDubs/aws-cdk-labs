from aws_cdk import Acknowledgment, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from constructs import Construct


class WildRydesStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The website: a private bucket that only CloudFront can read
        website_bucket = s3.Bucket(
            self,
            "WebsiteBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        Validations.of(website_bucket).acknowledge(
            Acknowledgment(
                id="AwsSolutions-S1",
                reason="Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
            )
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

        website_url = f"https://{distribution.distribution_domain_name}"
        CfnOutput(self, "WebsiteUrl", value=website_url)

        # Riders: a Cognito user pool they sign up to, and an app client for the website
        user_pool = cognito.UserPool(
            self,
            "Riders",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.DESTROY,
        )
        Validations.of(user_pool).acknowledge(
            Acknowledgment(id="AwsSolutions-COG2", reason="The source lab signs riders in with a password only."),
            Acknowledgment(
                id="AwsSolutions-COG8",
                reason="The Plus feature plan (threat protection) is charged per user; this lab uses Essentials.",
            ),
        )
        client = user_pool.add_client(
            "WebsiteClient",
            auth_flows=cognito.AuthFlow(user_password=True, user_srp=True),
            prevent_user_existence_errors=True,
        )

        # Rides: one item per ride, keyed by its ID
        rides = dynamodb.TableV2(
            self,
            "Rides",
            partition_key=dynamodb.Attribute(name="RideId", type=dynamodb.AttributeType.STRING),
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # RequestUnicorn: picks a unicorn and records the ride
        log_group = logs.LogGroup(
            self,
            "RequestUnicornLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, "RequestUnicornRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)
        rides.grant(role, "dynamodb:PutItem")

        request_unicorn = lambda_.Function(
            self,
            "RequestUnicorn",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="request_unicorn.handler",
            code=lambda_.Code.from_asset("lambda"),
            role=role,
            log_group=log_group,
            environment={"TABLE_NAME": rides.table_name, "ALLOWED_ORIGIN": website_url},
        )
        Validations.of(request_unicorn).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )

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
