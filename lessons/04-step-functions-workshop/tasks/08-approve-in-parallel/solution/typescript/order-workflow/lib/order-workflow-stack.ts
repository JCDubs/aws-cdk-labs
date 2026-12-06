import * as cdk from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import * as sns from "aws-cdk-lib/aws-sns";
import * as subscriptions from "aws-cdk-lib/aws-sns-subscriptions";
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

    // Finish an order: approved or rejected, with the reason
    // Approve an order: record it and announce it, at the same time
    const recordApproval = tasks.DynamoUpdateItem.jsonata(this, "RecordApproval", {
      table,
      key: { orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}") },
      updateExpression: "SET #status = :status",
      expressionAttributeNames: { "#status": "status" },
      expressionAttributeValues: { ":status": tasks.DynamoAttributeValue.fromString("APPROVED") },
    });
    const announceApproval = tasks.EventBridgePutEvents.jsonata(this, "AnnounceApproval", {
      entries: [
        {
          source: "order-workflow",
          detailType: "OrderApproved",
          detail: sfn.TaskInput.fromObject({ orderId: "{% $orderId %}", total: "{% $total %}" }),
        },
      ],
    });
    const approveOrder = sfn.Parallel.jsonata(this, "ApproveOrder", {
      outputs: { orderId: "{% $orderId %}", status: "APPROVED" },
    });
    approveOrder.branch(recordApproval).branch(announceApproval);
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

    // 3. Big orders wait for a person to approve them
    const topic = new sns.Topic(this, "ApprovalTopic");
    const approverEmail = this.node.tryGetContext("approverEmail");
    if (approverEmail) {
      topic.addSubscription(new subscriptions.EmailSubscription(approverEmail));
    }

    const waitForApproval = tasks.SnsPublish.jsonata(this, "WaitForApproval", {
      topic,
      integrationPattern: sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
      subject: "An order needs your approval",
      message: sfn.TaskInput.fromText(
        "{% 'Order ' & $orderId & ' comes to ' & $string($total) & '. Task token: ' & $states.context.Task.Token %}",
      ),
      taskTimeout: sfn.Timeout.duration(cdk.Duration.hours(1)),
    });
    waitForApproval.addCatch(rejectOrder, { errors: ["States.Timeout"], assign: { reason: "NoAnswer" } });

    const isApproved = sfn.Choice.jsonata(this, "IsApproved", { assign: { reason: "NotApproved" } })
      .when(sfn.Condition.jsonata("{% $states.input.approved = true %}"), approveOrder)
      .otherwise(rejectOrder);
    const needsApproval = sfn.Choice.jsonata(this, "NeedsApproval")
      .when(sfn.Condition.jsonata("{% $total > 100 %}"), waitForApproval.next(isApproved))
      .otherwise(approveOrder);

    // The state machine, with every state written in JSONata
    const stateMachine = new sfn.StateMachine(this, "OrderWorkflow", {
      definitionBody: sfn.DefinitionBody.fromChainable(
        receiveOrder.next(saveOrder).next(checkStock).next(needsApproval),
      ),
      queryLanguage: sfn.QueryLanguage.JSONATA,
    });

    new cdk.CfnOutput(this, "StateMachineArn", { value: stateMachine.stateMachineArn });
    new cdk.CfnOutput(this, "TableName", { value: table.tableName });
  }
}
