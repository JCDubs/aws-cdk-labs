import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import * as sfn from "aws-cdk-lib/aws-stepfunctions";
import * as tasks from "aws-cdk-lib/aws-stepfunctions-tasks";
import { Construct } from "constructs";

export class OrderWorkflowStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // Every order, keyed on its id
    const table = new dynamodb.TableV2(this, "OrdersTable", {
      partitionKey: { name: "orderId", type: dynamodb.AttributeType.STRING },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // The stock service the workflow calls for each item
    const checkStockFunction = new NodejsFunction(this, "CheckStockFunction", {
      entry: "functions/check-stock.ts",
      runtime: lambda.Runtime.NODEJS_24_X,
    });

    // 1. Keep what the workflow needs in variables, then save the order
    const receiveOrder = sfn.Pass.jsonata(this, "ReceiveOrder", {
      assign: {
        orderId: "{% $states.input.orderId %}",
        items: "{% $states.input.items %}",
        total: "{% $sum($states.input.items.(price * quantity)) %}",
      },
    });
    const saveOrder = tasks.DynamoPutItem.jsonata(this, "SaveOrder", {
      table,
      item: {
        orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}"),
        status: tasks.DynamoAttributeValue.fromString("RECEIVED"),
        total: tasks.DynamoAttributeValue.numberFromString("{% $string($total) %}"),
      },
    });

    // 2. Check the stock of each item, retrying when the stock service is down
    const checkItem = tasks.LambdaInvoke.jsonata(this, "CheckItem", {
      lambdaFunction: checkStockFunction,
      outputs: "{% $states.result.Payload %}",
    });
    checkItem.addRetry({
      errors: ["StockServiceUnavailable"],
      interval: cdk.Duration.seconds(1),
      maxAttempts: 3,
      backoffRate: 2,
      jitterStrategy: sfn.JitterType.FULL,
    });
    const checkStock = sfn.Map.jsonata(this, "CheckStock", {
      items: sfn.ProvideItems.jsonata("{% $items %}"),
      maxConcurrency: 5,
    });
    checkStock.itemProcessor(checkItem);

    // Reject an order, with the reason
    const rejectOrder = tasks.DynamoUpdateItem.jsonata(this, "RejectOrder", {
      table,
      key: { orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}") },
      updateExpression: "SET #status = :status, #reason = :reason",
      expressionAttributeNames: { "#status": "status", "#reason": "reason" },
      expressionAttributeValues: {
        ":status": tasks.DynamoAttributeValue.fromString("REJECTED"),
        ":reason": tasks.DynamoAttributeValue.fromString("{% $reason %}"),
      },
      outputs: { orderId: "{% $orderId %}", status: "REJECTED", reason: "{% $reason %}" },
    });
    const orderFailed = sfn.Fail.jsonata(this, "OrderFailed", {
      error: "OrderFailed",
      cause: "The stock service didn't answer, even after three retries.",
    });
    checkStock.addCatch(rejectOrder, { errors: ["OutOfStock"], assign: { reason: "OutOfStock" } });
    checkStock.addCatch(orderFailed, { errors: ["States.ALL"] });

    // The state machine, with every state written in JSONata
    const stateMachine = new sfn.StateMachine(this, "OrderWorkflow", {
      definitionBody: sfn.DefinitionBody.fromChainable(
        receiveOrder.next(saveOrder).next(checkStock),
      ),
      queryLanguage: sfn.QueryLanguage.JSONATA,
    });

    new cdk.CfnOutput(this, "StateMachineArn", { value: stateMachine.stateMachineArn });
    new cdk.CfnOutput(this, "TableName", { value: table.tableName });
  }
}
