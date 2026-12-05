import * as cdk from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import { Construct } from "constructs";

export interface GitHubDeployRoleStackProps extends cdk.StackProps {
  readonly repository: string;
  readonly environment: string;
}

/** A role GitHub Actions can assume through OIDC to deploy CDK apps, with no stored keys. */
export class GitHubDeployRoleStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: GitHubDeployRoleStackProps) {
    super(scope, id, props);

    // Trust tokens issued by GitHub Actions (one provider per account)
    const provider = new iam.OidcProviderNative(this, "GitHubOidc", {
      url: "https://token.actions.githubusercontent.com",
      clientIds: ["sts.amazonaws.com"],
    });

    // Only workflows in your repository, running in this environment, may assume the role
    const role = new iam.Role(this, "DeployRole", {
      maxSessionDuration: cdk.Duration.hours(1),
      assumedBy: new iam.WebIdentityPrincipal(provider.oidcProviderArn, {
        StringEquals: {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": `repo:${props.repository}:environment:${props.environment}`,
        },
      }),
    });

    // It may only assume the CDK bootstrap roles, which do the actual deploying
    role.addToPolicy(
      new iam.PolicyStatement({
        actions: ["sts:AssumeRole"],
        resources: [`arn:${this.partition}:iam::${this.account}:role/cdk-hnb659fds-*-${this.account}-${this.region}`],
      }),
    );
    cdk.Validations.of(role).acknowledge({
      id: "AwsSolutions-IAM5",
      reason: "Scoped to this account's CDK bootstrap roles.",
    });

    new cdk.CfnOutput(this, "DeployRoleArn", { value: role.roleArn });
  }
}
