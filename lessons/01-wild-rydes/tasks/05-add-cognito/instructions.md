## Let riders sign up with Cognito

In the workshop, the Amplify CLI adds a Cognito **user pool** (the directory of riders) and an **app client** (what the website uses to talk to it). Here you declare both.

::: python
Add the import:

```python
from aws_cdk import aws_cognito as cognito
```

Then, after the `WebsiteUrl` output and before the deployment:

```python
        # Riders: a Cognito user pool they sign up to, and an app client for the website
        user_pool = cognito.UserPool(
            self,
            "Riders",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.DESTROY,
        )
        client = user_pool.add_client(
            "WebsiteClient",
            auth_flows=cognito.AuthFlow(user_password=True, user_srp=True),
            prevent_user_existence_errors=True,
        )
```
:::
::: typescript
Add the import:

```typescript
import * as cognito from "aws-cdk-lib/aws-cognito";
```

Then, after the `WebsiteUrl` output and before the deployment:

```typescript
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
    const client = userPool.addClient("WebsiteClient", {
      authFlows: { userPassword: true, userSrp: true },
      preventUserExistenceErrors: true,
    });
```
:::

What each part does:

- **Self sign-up and email sign-in.** Riders register themselves, with their email address as their user name. `auto_verify` / `autoVerify` makes Cognito email them a code to prove the address is theirs, just like the workshop.
- **A password policy.** Spelling it out fixes cdk-nag's **COG1** rule, and documents the rule your page's users will meet.
- **`RemovalPolicy.DESTROY`.** The CDK *keeps* user pools by default when a stack is deleted, because losing every user's account is hard to undo. For a lab you want it gone; for a real app you'd leave the default.
- **The app client** is what the page sends in every Cognito call. It has no secret (a web page can't keep one), and it allows the `USER_PASSWORD_AUTH` flow the page uses to sign in. `prevent_user_existence_errors` / `preventUserExistenceErrors` stops the sign-in error from revealing whether an email address is registered.

### Run cdk-nag

```bash
cdk synth
```

cdk-nag now reports two findings on the user pool:

- **AwsSolutions-COG2:** no multi-factor authentication (MFA).
- **AwsSolutions-COG8:** the pool isn't on the Plus feature plan, which adds threat protection.

The workshop signs riders in with a password only, and the Plus plan is charged per user. Acknowledge both, after the user pool:

::: python
```python
        Validations.of(user_pool).acknowledge(
            Acknowledgment(id="AwsSolutions-COG2", reason="The source lab signs riders in with a password only."),
            Acknowledgment(
                id="AwsSolutions-COG8",
                reason="The Plus feature plan (threat protection) is charged per user; this lab uses Essentials.",
            ),
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(userPool).acknowledge(
      { id: "AwsSolutions-COG2", reason: "The source lab signs riders in with a password only." },
      {
        id: "AwsSolutions-COG8",
        reason: "The Plus feature plan (threat protection) is charged per user; this lab uses Essentials.",
      },
    );
```
:::

Run `cdk synth` again until it succeeds, then press **Check**.
