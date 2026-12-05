## Ride a unicorn

The workshop ends by asking you to register, sign in and request a unicorn, then check the ride was saved in DynamoDB. Do that yourself, then let the lab check do it again in code.

### 1. Try it in a browser (optional)

Open the **WebsiteUrl** from the deploy output in a new browser tab.

1. Enter your email address and a password that meets the policy (at least 8 characters, with upper and lower case, a digit and a symbol), and press **Register**.
2. Cognito emails you a code. Enter it and press **Verify**.
3. Press **Sign in**, then **Request unicorn**. The page shows which unicorn is on its way, its ETA and the ride's ID.

Cognito's built-in email sender only sends a few emails a day, which is plenty for this. If the email doesn't arrive, skip ahead: the lab check doesn't need it.

To see the ride, open the DynamoDB console, find the table whose name starts with `WildRydes-{Language}-Rides`, and explore its items.

### 2. Run the lab check

Press **Check**. It does what the workshop asks you to verify, against what you deployed:

1. loads your site and its `config.json`, and confirms the settings match your stack;
2. creates a test rider in your user pool with an `@example.com` address (as an administrator, so no email is sent) and signs in with the website's app client;
3. requests a ride **without** a token and expects 401: the authorizer must turn it away;
4. requests a ride **with** the token and expects 201 with a `RideId` and a unicorn;
5. reads the ride from the table and checks it's for the same rider;
6. deletes the test rider, whatever happened.

If a step fails, the message says which and what came back.
