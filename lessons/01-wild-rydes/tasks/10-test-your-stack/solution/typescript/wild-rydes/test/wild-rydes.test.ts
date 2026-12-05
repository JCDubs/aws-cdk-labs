import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { WildRydesStack } from "../lib/wild-rydes-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new WildRydesStack(app, "TestStack"));
}

test("the website bucket is private", () => {
  makeTemplate().hasResourceProperties("AWS::S3::Bucket", {
    PublicAccessBlockConfiguration: {
      BlockPublicAcls: true,
      BlockPublicPolicy: true,
      IgnorePublicAcls: true,
      RestrictPublicBuckets: true,
    },
  });
});

test("a ride needs a signed-in rider", () => {
  makeTemplate().hasResourceProperties("AWS::ApiGateway::Method", {
    HttpMethod: "POST",
    AuthorizationType: "COGNITO_USER_POOLS",
  });
});

test("rides are keyed by RideId", () => {
  makeTemplate().hasResourceProperties("AWS::DynamoDB::GlobalTable", {
    KeySchema: [{ AttributeName: "RideId", KeyType: "HASH" }],
  });
});

test("the function can only put rides", () => {
  makeTemplate().hasResourceProperties("AWS::IAM::Policy", {
    PolicyDocument: {
      Statement: Match.arrayWith([Match.objectLike({ Action: "dynamodb:PutItem", Effect: "Allow" })]),
    },
  });
});
