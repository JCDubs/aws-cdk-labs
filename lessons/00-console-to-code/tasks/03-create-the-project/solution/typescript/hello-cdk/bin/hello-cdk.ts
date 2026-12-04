#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { HelloCdkStack } from "../lib/hello-cdk-stack";

const app = new cdk.App();
// The construct ID becomes the stack's name in CloudFormation.
new HelloCdkStack(app, "HelloCdk-TypeScript");
