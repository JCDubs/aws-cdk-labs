#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { UserProfileStack } from "../lib/user-profile-stack";

const app = new cdk.App();
new UserProfileStack(app, "UserProfile-TypeScript");
