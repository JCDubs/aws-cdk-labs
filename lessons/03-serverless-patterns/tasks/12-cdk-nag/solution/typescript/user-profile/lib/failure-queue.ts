import * as cdk from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import * as sqs from "aws-cdk-lib/aws-sqs";
import { Construct } from "constructs";

/** A queue where failed messages or events land, with an alarm that goes off when anything arrives. */
export class FailureQueue extends Construct {
  readonly queue: sqs.Queue;
  readonly alarm: cloudwatch.Alarm;

  constructor(scope: Construct, id: string) {
    super(scope, id);

    // Keep failures for the longest time SQS allows, so you have time to look at them
    this.queue = new sqs.Queue(this, "Queue", {
      retentionPeriod: cdk.Duration.days(14),
      enforceSSL: true,
    });

    // One failed message is one too many: alarm as soon as any are waiting
    this.alarm = this.queue
      .metricApproximateNumberOfMessagesVisible({ period: cdk.Duration.minutes(1) })
      .createAlarm(this, "Alarm", {
        threshold: 1,
        evaluationPeriods: 1,
        comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
        treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
        alarmDescription: "Messages have failed and are waiting in the failure queue.",
      });

    cdk.Validations.of(this.queue).acknowledge({
      id: "AwsSolutions-SQS3",
      reason: "This queue is where failures end up, so it has no dead-letter queue of its own.",
    });
  }
}
