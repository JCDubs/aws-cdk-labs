import * as cdk from "aws-cdk-lib";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { Match, Template } from "aws-cdk-lib/assertions";
import { QueueProcessor, QueueProcessorProps } from "../lib/queue-processor";

// A stack with nothing in it but a QueueProcessor and a small function
function makeTemplate(props: Partial<QueueProcessorProps> = {}): Template {
  const stack = new cdk.Stack();
  const handler = new lambda.Function(stack, "Handler", {
    runtime: lambda.Runtime.NODEJS_24_X,
    handler: "index.handler",
    code: lambda.Code.fromInline("exports.handler = async () => {};"),
    timeout: cdk.Duration.seconds(10),
  });
  new QueueProcessor(stack, "Processor", { handler, ...props });
  return Template.fromStack(stack);
}

test("messages go to the failure queue after three tries", () => {
  makeTemplate().hasResourceProperties("AWS::SQS::Queue", {
    RedrivePolicy: { maxReceiveCount: 3, deadLetterTargetArn: Match.anyValue() },
  });
});

test("the visibility timeout is six times the function's timeout", () => {
  makeTemplate().hasResourceProperties("AWS::SQS::Queue", { VisibilityTimeout: 60 });
});

test("the function reports batch item failures", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::EventSourceMapping", {
    BatchSize: 10,
    FunctionResponseTypes: ["ReportBatchItemFailures"],
  });
});

test("the failure queue has an alarm", () => {
  makeTemplate().hasResourceProperties("AWS::CloudWatch::Alarm", {
    MetricName: "ApproximateNumberOfMessagesVisible",
    Threshold: 1,
  });
});

test("rejects a batch size over ten", () => {
  expect(() => makeTemplate({ batchSize: 11 })).toThrow(/batchSize/);
});
