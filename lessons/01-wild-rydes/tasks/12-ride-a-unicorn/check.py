import json
import secrets
import urllib.error
import urllib.request

from labkit.checks import aws_client, fail, http_get, identity, run, stack_outputs


def post(url: str, body: dict, token: str | None = None) -> tuple[int, str]:
    headers = {"Content-Type": "application/json", **({"Authorization": token} if token else {})}
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


@run
def check(ctx):
    identity()
    name = ctx.stack_name("WildRydes")
    site = stack_outputs(name).get("WebsiteUrl")
    if not site:
        fail(f"Couldn't find the WebsiteUrl output of {name}. Finish the deploy task first.")
    resources = aws_client("cloudformation").describe_stack_resources(StackName=name)["StackResources"]
    by_type = {}
    for resource in resources:
        by_type.setdefault(resource["ResourceType"], []).append(resource["PhysicalResourceId"])
    pool_id = by_type.get("AWS::Cognito::UserPool", [None])[0]
    table = (by_type.get("AWS::DynamoDB::GlobalTable") or by_type.get("AWS::DynamoDB::Table") or [None])[0]
    if not pool_id or not table:
        fail(f"{name} should have a user pool and a table. Deploy the finished stack first.")

    # 1. The website and its settings
    status, page = http_get(site)
    if status != 200 or "Wild Rydes" not in page:
        fail(
            f"{site} answered HTTP {status} without the Wild Rydes page. Wait a minute for CloudFront, then check again."
        )
    status, body = http_get(f"{site}/config.json")
    try:
        config = json.loads(body)
        client_id = config["cognito"]["userPoolClientId"]
        api_url = config["api"]["invokeUrl"]
    except (json.JSONDecodeError, KeyError, TypeError):
        fail(
            f"{site}/config.json (HTTP {status}) doesn't have the client ID and API URL. Check task 9 and deploy again."
        )
    if config["cognito"].get("userPoolId") != pool_id:
        fail("config.json names a different user pool from the one in your stack. Deploy again.")

    # 2. A test rider, made by an admin so no email goes to a made-up address
    cognito = aws_client("cognito-idp")
    email = f"lab-check-{secrets.token_hex(4)}@example.com"
    password = f"Unicorn-{secrets.token_urlsafe(12)}1!"
    cognito.admin_create_user(
        UserPoolId=pool_id,
        Username=email,
        UserAttributes=[{"Name": "email", "Value": email}, {"Name": "email_verified", "Value": "true"}],
        MessageAction="SUPPRESS",
    )
    try:
        cognito.admin_set_user_password(UserPoolId=pool_id, Username=email, Password=password, Permanent=True)
        tokens = cognito.initiate_auth(
            ClientId=client_id,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": email, "PASSWORD": password},
        )["AuthenticationResult"]

        # 3. No token, no unicorn
        ride = {"PickupLocation": {"Latitude": 47.6174755835663, "Longitude": -122.28837066650185}}
        status, body = post(f"{api_url}ride", ride)
        if status != 401:
            fail(f"POST /ride without a token answered HTTP {status}, not 401. Protect it with the Cognito authorizer.")

        # 4. Signed in: a unicorn is on its way
        status, body = post(f"{api_url}ride", ride, tokens["IdToken"])
        if status != 201:
            fail(f"POST /ride with a rider's token answered HTTP {status}: {body[:300]}")
        answer = json.loads(body)
        if not answer.get("RideId") or not answer.get("Unicorn", {}).get("Name"):
            fail(f"RequestUnicorn's answer should have a RideId and a Unicorn: {body[:300]}")

        # 5. The ride is recorded
        item = aws_client("dynamodb").get_item(TableName=table, Key={"RideId": {"S": answer["RideId"]}}).get("Item")
        if not item:
            fail(f"Ride {answer['RideId']} isn't in the {table} table. Does RequestUnicorn put the item?")
        if item.get("User", {}).get("S") != answer.get("Rider"):
            fail("The ride in the table is for a different rider from the one in the answer.")
    finally:
        cognito.admin_delete_user(UserPoolId=pool_id, Username=email)
    return f"Lab check passed: {answer['Unicorn']['Name']} is on the way, and ride {answer['RideId']} is in the table."
