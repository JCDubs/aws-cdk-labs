import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { HelloCdkStack } from "../lib/hello-cdk-stack.ts";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new HelloCdkStack(app, "TestStack"));
}

Deno.test("the function says hello", () => {
  const template = makeTemplate();
  template.resourceCountIs("AWS::Lambda::Function", 1);
  template.hasResourceProperties("AWS::Lambda::Function", {
    Runtime: "nodejs24.x",
    Code: { ZipFile: Match.stringLikeRegexp("Hello") },
  });
});

Deno.test("the function has a public URL", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::Url", { AuthType: "NONE" });
});

Deno.test("logs are kept for a week", () => {
  makeTemplate().hasResourceProperties("AWS::Logs::LogGroup", { RetentionInDays: 7 });
});

Deno.test("no managed policies", () => {
  makeTemplate().hasResourceProperties("AWS::IAM::Role", { ManagedPolicyArns: Match.absent() });
});
