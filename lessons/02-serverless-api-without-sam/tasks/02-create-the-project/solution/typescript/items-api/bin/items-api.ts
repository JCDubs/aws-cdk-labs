#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { ItemsApiStack } from "../lib/items-api-stack";

const app = new cdk.App();
new ItemsApiStack(app, "ItemsApi-TypeScript");
