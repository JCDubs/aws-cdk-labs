#!/usr/bin/env node
// The CDK app: it creates the stacks and synthesises them when the CLI runs it.
import * as cdk from "aws-cdk-lib";
import { AwsSolutionsChecks } from "cdk-nag";
import { WildRydesStack } from "../lib/wild-rydes-stack";

const app = new cdk.App();
new WildRydesStack(app, "WildRydes-TypeScript");

// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));

app.synth();
