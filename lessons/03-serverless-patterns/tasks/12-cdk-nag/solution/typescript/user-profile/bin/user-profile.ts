#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { AwsSolutionsChecks } from "cdk-nag";
import { UserProfileStack } from "../lib/user-profile-stack";

const app = new cdk.App();
new UserProfileStack(app, "UserProfile-TypeScript");

// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
