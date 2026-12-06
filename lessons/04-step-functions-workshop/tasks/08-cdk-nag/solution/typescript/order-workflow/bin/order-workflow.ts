#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { AwsSolutionsChecks } from "cdk-nag";
import { OrderWorkflowStack } from "../lib/order-workflow-stack";

const app = new cdk.App();
new OrderWorkflowStack(app, "OrderWorkflow-TypeScript");

// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
