import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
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

    // Where address events that keep failing will go (you'll connect it in task 10)
    const failedAddresses = new FailureQueue(this, "FailedAddresses");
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
