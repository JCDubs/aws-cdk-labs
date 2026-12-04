from aws_cdk import Acknowledgment, CfnOutput, Duration, Stack, Validations
from aws_cdk import aws_iam as iam
from constructs import Construct


class GitHubDeployRoleStack(Stack):
    """A role GitHub Actions can assume through OIDC to deploy CDK apps, with no stored keys."""

    def __init__(self, scope: Construct, construct_id: str, *, repository: str, environment: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Trust tokens issued by GitHub Actions (one provider per account)
        provider = iam.OidcProviderNative(
            self,
            "GitHubOidc",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
        )

        # Only workflows in your repository, running in this environment, may assume the role
        role = iam.Role(
            self,
            "DeployRole",
            max_session_duration=Duration.hours(1),
            assumed_by=iam.WebIdentityPrincipal(
                provider.oidc_provider_arn,
                conditions={
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                        "token.actions.githubusercontent.com:sub": f"repo:{repository}:environment:{environment}",
                    }
                },
            ),
        )

        # It may only assume the CDK bootstrap roles, which do the actual deploying
        role.add_to_policy(
            iam.PolicyStatement(
                actions=["sts:AssumeRole"],
                resources=[
                    f"arn:{self.partition}:iam::{self.account}:role/cdk-hnb659fds-*-{self.account}-{self.region}"
                ],
            )
        )
        Validations.of(role).acknowledge(
            Acknowledgment(id="AwsSolutions-IAM5", reason="Scoped to this account's CDK bootstrap roles.")
        )

        CfnOutput(self, "DeployRoleArn", value=role.role_arn)
