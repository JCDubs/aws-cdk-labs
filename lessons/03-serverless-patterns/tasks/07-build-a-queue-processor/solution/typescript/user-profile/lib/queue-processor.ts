import * as cdk from "aws-cdk-lib";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as sources from "aws-cdk-lib/aws-lambda-event-sources";
import * as sqs from "aws-cdk-lib/aws-sqs";
import { Construct } from "constructs";
import { FailureQueue } from "./failure-queue";

export interface QueueProcessorProps {
  /** The function that processes the queue's messages. */
  readonly handler: lambda.Function;
  /** How many messages the function gets at once, from 1 to 10. */
  readonly batchSize?: number;
  /** How many times a message is tried before it goes to the failure queue, from 1 to 10. */
  readonly maxReceiveCount?: number;
}

/** A queue, a function that works through it in batches, and a failure queue for messages that keep failing. */
export class QueueProcessor extends Construct {
  readonly queue: sqs.Queue;
  readonly failures: FailureQueue;

  constructor(scope: Construct, id: string, props: QueueProcessorProps) {
    super(scope, id);
    const batchSize = props.batchSize ?? 10;
    const maxReceiveCount = props.maxReceiveCount ?? 3;

    // Fail at synth time, with a clear message, rather than at deploy time
    if (batchSize < 1 || batchSize > 10) {
      throw new Error(`batchSize must be between 1 and 10, not ${batchSize}.`);
    }
    if (maxReceiveCount < 1 || maxReceiveCount > 10) {
      throw new Error(`maxReceiveCount must be between 1 and 10, not ${maxReceiveCount}.`);
    }
    if (!props.handler.timeout) {
      throw new Error("Give the handler a timeout, so the queue's visibility timeout can be set from it.");
    }

    this.failures = new FailureQueue(this, "Failures");
    this.queue = new sqs.Queue(this, "Queue", {
      // AWS recommends at least six times the function's timeout
      visibilityTimeout: cdk.Duration.seconds(props.handler.timeout.toSeconds() * 6),
      enforceSSL: true,
      deadLetterQueue: { queue: this.failures.queue, maxReceiveCount },
    });

    // Lambda polls the queue and calls the handler with batches of messages
    props.handler.addEventSource(
      new sources.SqsEventSource(this.queue, { batchSize, reportBatchItemFailures: true }),
    );
  }
}
