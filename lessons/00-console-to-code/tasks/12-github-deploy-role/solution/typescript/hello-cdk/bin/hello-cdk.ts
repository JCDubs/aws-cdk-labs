#!/usr/bin/env node
// The CDK app: it creates the stacks and synthesises them when the CLI runs it.
import * as cdk from "aws-cdk-lib";
import { AwsSolutionsChecks } from "cdk-nag";
import { GitHubDeployRoleStack } from "../lib/github-deploy-role-stack";
import { HelloCdkStack } from "../lib/hello-cdk-stack";

const GITHUB_REPOSITORY = "your-github-name/aws-cdk-labs"; // <- your fork

const app = new cdk.App();
new HelloCdkStack(app, "HelloCdk-TypeScript");
new GitHubDeployRoleStack(app, "GitHubDeployRole", { repository: GITHUB_REPOSITORY, environment: "aws-sandbox" });

// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));

app.synth();
