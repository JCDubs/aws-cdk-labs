import * as cdk from "aws-cdk-lib";
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import { HttpLambdaIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import { Construct } from "constructs";

export class ItemsApiStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // The table the tutorial creates in the console: one item per id
    const table = new dynamodb.TableV2(this, "ItemsTable", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // One function handles every route, as in the tutorial
    const itemsFunction = new NodejsFunction(this, "ItemsFunction", {
      entry: "functions/items.ts",
      runtime: lambda.Runtime.NODEJS_24_X,
      tracing: lambda.Tracing.ACTIVE,
      environment: {
        TABLE_NAME: table.tableName,
        POWERTOOLS_SERVICE_NAME: "items-api",
      },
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

    // The URL to call, printed after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
  }
}
