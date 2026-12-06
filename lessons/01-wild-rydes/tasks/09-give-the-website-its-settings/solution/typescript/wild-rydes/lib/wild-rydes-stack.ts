import * as cdk from "aws-cdk-lib";
import * as apigateway from "aws-cdk-lib/aws-apigateway";
import * as cloudfront from "aws-cdk-lib/aws-cloudfront";
import * as origins from "aws-cdk-lib/aws-cloudfront-origins";
import * as cognito from "aws-cdk-lib/aws-cognito";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as nodejs from "aws-cdk-lib/aws-lambda-nodejs";
import * as logs from "aws-cdk-lib/aws-logs";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as s3deploy from "aws-cdk-lib/aws-s3-deployment";
import { Construct } from "constructs";

export class WildRydesStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // The website: a private bucket that only CloudFront can read
    const websiteBucket = new s3.Bucket(this, "WebsiteBucket", {
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      enforceSSL: true,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: true,
    });
    cdk.Validations.of(websiteBucket).acknowledge({
      id: "AwsSolutions-S1",
      reason: "Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
    });

    const distribution = new cloudfront.Distribution(this, "Website", {
      defaultBehavior: {
        origin: origins.S3BucketOrigin.withOriginAccessControl(websiteBucket),
        viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
      },
      defaultRootObject: "index.html",
    });
    cdk.Validations.of(distribution).acknowledge(
      { id: "AwsSolutions-CFR1", reason: "Wild Rydes is open to riders in every country." },
      { id: "AwsSolutions-CFR2", reason: "No AWS WAF for a lab site: it has a monthly cost." },
      {
        id: "AwsSolutions-CFR3",
        reason: "Lab site: access logs would need a separate logging bucket, which this lesson leaves out.",
      },
      {
        id: "AwsSolutions-CFR4",
        reason: "The default cloudfront.net certificate can't set a minimum TLS version; a custom domain can.",
      },
    );

    const websiteUrl = `https://${distribution.distributionDomainName}`;
    new cdk.CfnOutput(this, "WebsiteUrl", { value: websiteUrl });

    // Riders: a Cognito user pool they sign up to, and an app client for the website
    const userPool = new cognito.UserPool(this, "Riders", {
      selfSignUpEnabled: true,
      signInAliases: { email: true },
      autoVerify: { email: true },
      passwordPolicy: {
        minLength: 8,
        requireLowercase: true,
        requireUppercase: true,
        requireDigits: true,
        requireSymbols: true,
      },
      accountRecovery: cognito.AccountRecovery.EMAIL_ONLY,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    cdk.Validations.of(userPool).acknowledge(
      { id: "AwsSolutions-COG2", reason: "The source lab signs riders in with a password only." },
      {
        id: "AwsSolutions-COG8",
        reason: "The Plus feature plan (threat protection) is charged per user; this lab uses Essentials.",
      },
    );
    const client = userPool.addClient("WebsiteClient", {
      authFlows: { userPassword: true, userSrp: true },
      preventUserExistenceErrors: true,
    });

    // Rides: one item per ride, keyed by its ID
    const rides = new dynamodb.TableV2(this, "Rides", {
      partitionKey: { name: "RideId", type: dynamodb.AttributeType.STRING },
      pointInTimeRecoverySpecification: { pointInTimeRecoveryEnabled: true },
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // RequestUnicorn: picks a unicorn and records the ride
    const logGroup = new logs.LogGroup(this, "RequestUnicornLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, "RequestUnicornRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    logGroup.grantWrite(role);
    rides.grant(role, "dynamodb:PutItem");

    const requestUnicorn = new nodejs.NodejsFunction(this, "RequestUnicorn", {
      runtime: lambda.Runtime.NODEJS_24_X,
      entry: "lambda/request-unicorn.ts",
      role,
      logGroup,
      environment: { TABLE_NAME: rides.tableName, ALLOWED_ORIGIN: websiteUrl },
    });
    cdk.Validations.of(requestUnicorn).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });

    // The API: POST /ride, for signed-in riders only
    const api = new apigateway.RestApi(this, "WildRydesApi");
    cdk.Validations.of(api).acknowledge(
      {
        id: "AwsSolutions-APIG1",
        reason: "API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
      },
      {
        id: "AwsSolutions-APIG6",
        reason: "API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
      },
      { id: "AwsSolutions-APIG3", reason: "No AWS WAF for a lab API: it has a monthly cost." },
    );
    const authorizer = new apigateway.CognitoUserPoolsAuthorizer(this, "RidersAuthorizer", {
      cognitoUserPools: [userPool],
    });

    const rideRequest = api.addModel("RideRequest", {
      contentType: "application/json",
      schema: {
        schema: apigateway.JsonSchemaVersion.DRAFT4,
        type: apigateway.JsonSchemaType.OBJECT,
        required: ["PickupLocation"],
        properties: {
          PickupLocation: {
            type: apigateway.JsonSchemaType.OBJECT,
            required: ["Latitude", "Longitude"],
            properties: {
              Latitude: { type: apigateway.JsonSchemaType.NUMBER },
              Longitude: { type: apigateway.JsonSchemaType.NUMBER },
            },
          },
        },
      },
    });

    const ride = api.root.addResource("ride");
    ride.addMethod("POST", new apigateway.LambdaIntegration(requestUnicorn), {
      authorizer,
      authorizationType: apigateway.AuthorizationType.COGNITO,
      requestModels: { "application/json": rideRequest },
      requestValidatorOptions: { validateRequestBody: true, validateRequestParameters: true },
    });

    // Let the website, and only the website, call the API from the browser
    ride.addCorsPreflight({
      allowOrigins: [websiteUrl],
      allowMethods: ["POST"],
      allowHeaders: ["Authorization", "Content-Type"],
    });
    api.addGatewayResponse("ClientErrors", {
      type: apigateway.ResponseType.DEFAULT_4XX,
      responseHeaders: { "Access-Control-Allow-Origin": `'${websiteUrl}'` },
    });

    // Copy the website, and the settings it needs, into the bucket
    const deployment = new s3deploy.BucketDeployment(this, "DeployWebsite", {
      sources: [
        s3deploy.Source.asset("frontend"),
        s3deploy.Source.jsonData("config.json", {
          cognito: {
            region: this.region,
            userPoolId: userPool.userPoolId,
            userPoolClientId: client.userPoolClientId,
          },
          api: { invokeUrl: api.url },
        }),
      ],
      destinationBucket: websiteBucket,
      distribution,
      logGroup: new logs.LogGroup(this, "DeployWebsiteLogs", {
        retention: logs.RetentionDays.ONE_WEEK,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });
    // Acknowledge the findings on the function the CDK made to copy the files
    cdk.Validations.of(deployment.handlerRole.node.scope!).acknowledge(
      {
        id: "AwsSolutions-IAM4",
        reason: "The CDK's BucketDeployment function uses the AWS managed basic execution policy.",
      },
      {
        id: "AwsSolutions-IAM5",
        reason: "The CDK's BucketDeployment function needs wildcard S3 actions to copy and prune files.",
      },
      { id: "AwsSolutions-L1", reason: "The CDK chooses the BucketDeployment function's runtime." },
    );
  }
}
