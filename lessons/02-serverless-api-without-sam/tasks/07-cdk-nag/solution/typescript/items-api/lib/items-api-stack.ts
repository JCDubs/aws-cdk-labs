import * as cdk from "aws-cdk-lib";
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import { HttpLambdaIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import * as logs from "aws-cdk-lib/aws-logs";
import { Construct } from "constructs";

export class ItemsApiStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // The table the tutorial creates in the console: one item per id
    const table = new dynamodb.TableV2(this, "ItemsTable", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // The function's own log group, and a role that can only write there
    const functionLogs = new logs.LogGroup(this, "ItemsFunctionLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, "ItemsFunctionRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    functionLogs.grantWrite(role);
    cdk.Validations.of(role).acknowledge({
      id: "AwsSolutions-IAM5[Resource::*]",
      reason: "X-Ray's PutTraceSegments and PutTelemetryRecords don't support resource-level permissions.",
    });

    // One function handles every route, as in the tutorial
    const itemsFunction = new NodejsFunction(this, "ItemsFunction", {
      entry: "functions/items.ts",
      runtime: lambda.Runtime.NODEJS_24_X,
      tracing: lambda.Tracing.ACTIVE,
      role,
      logGroup: functionLogs,
      environment: {
        TABLE_NAME: table.tableName,
        POWERTOOLS_SERVICE_NAME: "items-api",
      },
    });
    cdk.Validations.of(itemsFunction).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });

    // Let the function read and write the table's items, and nothing else in DynamoDB
    table.grantReadWriteData(itemsFunction);

    // The HTTP API, and one integration that sends every route to the function
    const api = new apigwv2.HttpApi(this, "ItemsApi");
    const integration = new HttpLambdaIntegration("ItemsIntegration", itemsFunction);
    api.addRoutes({
      path: "/items",
      methods: [apigwv2.HttpMethod.GET, apigwv2.HttpMethod.PUT],
      integration,
    });
    api.addRoutes({
      path: "/items/{id}",
      methods: [apigwv2.HttpMethod.GET, apigwv2.HttpMethod.DELETE],
      integration,
    });
    cdk.Validations.of(api).acknowledge({
      id: "AwsSolutions-APIG4",
      reason: "Public on purpose, as in the tutorial, so you can call it with curl. It holds only test data.",
    });

    // Log every request the API receives, through the L1 stage underneath the L2
    const accessLogs = new logs.LogGroup(this, "ItemsApiAccessLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const cfnStage = api.defaultStage!.node.defaultChild as apigwv2.CfnStage;
    cfnStage.accessLogSettings = {
      destinationArn: accessLogs.logGroupArn,
      format: JSON.stringify({
        requestId: "$context.requestId",
        routeKey: "$context.routeKey",
        status: "$context.status",
        ip: "$context.identity.sourceIp",
        requestTime: "$context.requestTime",
      }),
    };

    // The URL to call, printed after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
  }
}
