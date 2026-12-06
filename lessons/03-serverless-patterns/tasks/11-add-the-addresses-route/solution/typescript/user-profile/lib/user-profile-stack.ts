import * as cdk from "aws-cdk-lib";
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import { HttpEventBridgeIntegration, HttpSqsIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as destinations from "aws-cdk-lib/aws-lambda-destinations";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import * as logs from "aws-cdk-lib/aws-logs";
import { Construct } from "constructs";
import { FailureQueue } from "./failure-queue";
import { QueueProcessor } from "./queue-processor";

export class UserProfileStack extends cdk.Stack {
  private readonly table: dynamodb.TableV2;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // One table for every user's addresses and favourites
    this.table = new dynamodb.TableV2(this, "ProfileTable", {
      partitionKey: { name: "userId", type: dynamodb.AttributeType.STRING },
      sortKey: { name: "itemId", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // Favourites: the API puts each request on a queue, and a function saves them in batches
    const favouritesFunction = this.newFunction("FavouritesFunction", "functions/favourites.ts");
    const favourites = new QueueProcessor(this, "Favourites", {
      handler: favouritesFunction,
      maxReceiveCount: 3,
    });

    // Addresses: the API puts each request on an event bus, and a rule sends it to a function
    const bus = new events.EventBus(this, "ProfileBus");
    const failedAddresses = new FailureQueue(this, "FailedAddresses");
    const addressesFunction = this.newFunction("AddressesFunction", "functions/addresses.ts", {
      retryAttempts: 2,
      onFailure: new destinations.SqsDestination(failedAddresses.queue),
    });
    new events.Rule(this, "AddressAddedRule", {
      eventBus: bus,
      eventPattern: { source: ["user-profile.api"], detailType: ["AddressAdded"] },
      targets: [new targets.LambdaFunction(addressesFunction)],
    });

    // The HTTP API hands each request straight to SQS or EventBridge: no function in between
    const api = new apigwv2.HttpApi(this, "ProfileApi");
    api.addRoutes({
      path: "/favourites",
      methods: [apigwv2.HttpMethod.POST],
      integration: new HttpSqsIntegration("FavouritesIntegration", {
        queue: favourites.queue,
        parameterMapping: new apigwv2.ParameterMapping()
          .custom("QueueUrl", favourites.queue.queueUrl)
          .custom("MessageBody", "$request.body"),
      }),
    });
    api.addRoutes({
      path: "/addresses",
      methods: [apigwv2.HttpMethod.POST],
      integration: new HttpEventBridgeIntegration("AddressesIntegration", {
        eventBusRef: bus.eventBusRef,
        parameterMapping: new apigwv2.ParameterMapping()
          .custom("Source", "user-profile.api")
          .custom("DetailType", "AddressAdded")
          .custom("Detail", "$request.body"),
      }),
    });

    // What you need after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
    new cdk.CfnOutput(this, "TableName", { value: this.table.tableName });
    new cdk.CfnOutput(this, "FavouritesFailureQueueUrl", { value: favourites.failures.queue.queueUrl });
  }

  /** A TypeScript function with its own log group and role, that may write to the table. */
  private newFunction(id: string, entry: string, extra: Partial<lambda.FunctionOptions> = {}): NodejsFunction {
    const logGroup = new logs.LogGroup(this, `${id}Logs`, {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, `${id}Role`, {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    logGroup.grantWrite(role);
    const fn = new NodejsFunction(this, id, {
      entry,
      runtime: lambda.Runtime.NODEJS_24_X,
      timeout: cdk.Duration.seconds(10),
      role,
      logGroup,
      environment: {
        TABLE_NAME: this.table.tableName,
        POWERTOOLS_SERVICE_NAME: "user-profile",
      },
      ...extra,
    });
    this.table.grantWriteData(fn);
    return fn;
  }
}
