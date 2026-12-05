# Lesson 1: Wild Rydes, Rebuilt in CDK: A Serverless Web App

Rebuild the [Wild Rydes serverless web application workshop](https://webapp.serverlessworkshops.io/) as one CDK stack, in Python or TypeScript. The workshop builds it by hand in the console; you write it, test it, check it with cdk-nag, deploy it with one command and remove it with another.

## What you'll build

Wild Rydes sends unicorns to pick riders up. By the end you'll have:

- a web page in a **private S3 bucket**, served over HTTPS by **CloudFront** and copied there by `BucketDeployment`;
- a **Cognito user pool** riders register with (email, verification code, password policy) and an app client for the page;
- a **DynamoDB** `Rides` table, keyed by `RideId`;
- **RequestUnicorn**, a Lambda function that picks a unicorn and records the ride, with a role that can only put items in that table;
- an **API Gateway** REST API with `POST /ride`, protected by a Cognito authorizer, with request validation and CORS limited to your site;
- a `config.json` the deploy writes from your stack's own values, so nothing is hard-coded.

Where it differs from the workshop:

| The workshop | This lesson |
| --- | --- |
| Amplify Console hosting from a CodeCommit repository | S3 and CloudFront with origin access control, files copied by `BucketDeployment` |
| A Vue app using the Amplify libraries | One small HTML page, written for this lesson, that calls Cognito and the API with `fetch` |
| The API URL pasted into `config.js` by hand | `config.json` written at deploy time from tokens |
| `AWSLambdaBasicExecutionRole` and an inline policy | Its own log group and a role built from grants, no managed policy |
| Node.js 18 | The newest generally available runtimes (Python 3.14, Node.js 24) |
| CORS open to any origin | CORS limited to your CloudFront address; request bodies validated |
| Console tests, console clean-up | Assertion tests, cdk-nag, an automated lab check and `cdk destroy` |

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stack, in the same order.

| Task | What you do | Needs AWS? |
| --- | --- | --- |
| 1. Create the project | `cdk init`, rename the stack | |
| 2. Turn on cdk-nag from the start | Install cdk-nag and register it before writing anything | |
| 3. Add the Wild Rydes page | Create `frontend/index.html` and read what it calls | |
| 4. Host the website on S3 and CloudFront | Bucket, distribution, `BucketDeployment`; acknowledge what cdk-nag finds | |
| 5. Let riders sign up with Cognito | User pool and app client | |
| 6. Create the Rides table | `TableV2` with point-in-time recovery | |
| 7. Write the RequestUnicorn function | Handler file, log group, least-privilege role | |
| 8. Put an API in front of it | REST API, Cognito authorizer, model and validator, CORS | |
| 9. Give the website its settings | Write `config.json` at deploy time with `Source.json_data` | |
| 10. Test your stack | Four assertion tests | |
| 11. Deploy Wild Rydes | `cdk diff`, `cdk deploy` | Yes |
| 12. Ride a unicorn | Try the site; the lab check signs in a test rider and requests a ride | Yes |
| 13. Clean up | `cdk destroy` | Yes |

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account and introduces `cdk init`, cdk-nag, tests and lab checks.
- To try the site yourself in task 12, an email address you can read (Cognito sends it a verification code). The lab check doesn't need one.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`, open **Lesson 1**, choose a language and start with task 1.

## Cost and clean-up

Everything is pay-per-use, and a lab run makes only a handful of requests: CloudFront requests and data transfer, Cognito monthly active users, API Gateway requests, Lambda invocations, DynamoDB on-demand requests and point-in-time recovery storage, and CloudWatch Logs. Check the AWS pricing pages for your Region.

The last task runs `cdk destroy`. Every resource that holds data (the bucket, the user pool, the table and the log groups) has `RemovalPolicy.DESTROY`, so it all goes with the stack. Left behind: one log group Lambda creates for the CDK's bucket auto-delete function, and the `CDKToolkit` bootstrap stack from lesson 0.

## Next

Lesson 2 builds a serverless API without SAM, and later lessons reuse this one's patterns: a private bucket behind CloudFront, a Cognito authorizer, grants instead of hand-written IAM, and settings passed by token.
