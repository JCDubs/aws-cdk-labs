## Add the Wild Rydes page

The workshop's website is a Vue app built with the Amplify libraries, deployed by the Amplify Console from a Git repository. This lesson is about the infrastructure, so it uses a much smaller page instead: one HTML file with no libraries and no build step. It does what the workshop asks you to verify: register, verify your email, sign in, and request a unicorn.

### 1. Create the file

In the terminal, in the `wild-rydes` folder:

```bash
mkdir frontend
touch frontend/index.html
```

(In PowerShell: `New-Item frontend/index.html`.) The file appears in the explorer: click it to open it. You don't need to type this one: press **Show solution** to fill it in, then read it.

### 2. Read what it does

It's plain HTML and JavaScript. The parts that matter for the infrastructure you're about to build:

- **It reads `config.json` when it loads.** That file holds the Region, the Cognito user pool and app client IDs, and the API's URL. You won't write it: the CDK writes it into the website's bucket when it deploys (task 9), so nothing is hard-coded and every deploy, in any account, gets the right values.
- **It talks to Amazon Cognito directly** with `fetch`: `SignUp` to register, `ConfirmSignUp` with the code Cognito emails you, and `InitiateAuth` with the `USER_PASSWORD_AUTH` flow to sign in. These calls need no AWS credentials, only the app client's ID, which is why the app client must not have a secret (task 5).
- **It calls `POST /ride`** on your API with the rider's ID token in the `Authorization` header and a body like `{"PickupLocation": {"Latitude": 47.6, "Longitude": -122.3}}`. API Gateway checks the token before your function runs (task 8).
- The page is served from a different domain (CloudFront's) from the API's, so the browser asks the API for permission first: that's **CORS**, and task 8 sets it up for your site only.

Press **Check** once the file is saved.
