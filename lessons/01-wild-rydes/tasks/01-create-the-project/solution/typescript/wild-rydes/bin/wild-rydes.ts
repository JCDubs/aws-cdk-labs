#!/usr/bin/env node
// The CDK app: it creates the stacks and synthesises them when the CLI runs it.
import * as cdk from "aws-cdk-lib";
import { WildRydesStack } from "../lib/wild-rydes-stack";

const app = new cdk.App();
new WildRydesStack(app, "WildRydes-TypeScript");

app.synth();
