// The CDK app: it creates the stacks and synthesises them when the CLI runs it.
import * as cdk from "aws-cdk-lib";
import { HelloCdkStack } from "../lib/hello-cdk-stack.ts";

const app = new cdk.App();
new HelloCdkStack(app, "HelloCdk-TypeScript");

app.synth();
