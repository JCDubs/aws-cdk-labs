#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { AwsSolutionsChecks } from "cdk-nag";
import { ItemsApiStack } from "../lib/items-api-stack";

const app = new cdk.App();
new ItemsApiStack(app, "ItemsApi-TypeScript");

// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
