import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { HelloCdkStack } from "../lib/hello-cdk-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new HelloCdkStack(app, "TestStack"));
}

test("the function says hello", () => {
  const template = makeTemplate();
  template.resourceCountIs("AWS::Lambda::Function", 1);
  template.hasResourceProperties("AWS::Lambda::Function", {
    Runtime: "nodejs24.x",
    Code: { ZipFile: Match.stringLikeRegexp("Hello") },
  });
});

test("the function has a public URL", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::Url", { AuthType: "NONE" });
});

test("logs are kept for a week", () => {
  makeTemplate().hasResourceProperties("AWS::Logs::LogGroup", { RetentionInDays: 7 });
});

test("no managed policies", () => {
  makeTemplate().hasResourceProperties("AWS::IAM::Role", { ManagedPolicyArns: Match.absent() });
});
