## Send requests and watch them arrive

First, put the API's URL in a shell variable, read from `outputs.json`, so you don't have to paste it into every command:

```bash
API=$(node -p "require('./outputs.json')['UserProfile-{Language}'].ApiUrl")
echo $API
```

`node -p` runs one line of JavaScript and prints the answer: here, the `ApiUrl` from the file. (Node.js is there because the CDK CLI needs it.) The URL already ends in `/`.

### Add a favourite

```bash
curl -i -X POST -H "Content-Type: application/json" -d '{"userId": "user-1", "propertyId": "property-1"}' "${API}favourites"
```

`-i` shows the status line: `HTTP/2 200`, with SQS's own answer as the body, including the new message's ID. That answer came back as soon as the message was stored: your function hadn't run yet.

### Add an address

```bash
curl -i -X POST -H "Content-Type: application/json" -d '{"userId": "user-1", "addressId": "home", "line1": "1 Test Street", "city": "Testville", "postcode": "T1 1ST"}' "${API}addresses"
```

`HTTP/2 200` again, with EventBridge's answer: `"FailedEntryCount":0` and the event's ID. The event is on the bus; the rule and the function take it from there.

On Windows PowerShell, set the variable with `$API = node -p "require('./outputs.json')['UserProfile-{Language}'].ApiUrl"`, type `curl.exe` so you get the real curl, and escape the quotes in the JSON: `-d "{\"userId\": \"user-1\", \"propertyId\": \"property-1\"}"`.

### Look in the table

A second or two later, both items are saved. Ask DynamoDB for everything `user-1` has:

```bash
TABLE=$(node -p "require('./outputs.json')['UserProfile-{Language}'].TableName")
aws dynamodb query --table-name "$TABLE" --key-condition-expression "userId = :u" --expression-attribute-values '{":u": {"S": "user-1"}}'
```

You'll see two items: `address#home` and `favourite#property-1`, each with an `addedAt` time a moment after you sent it. (Or open the table in the DynamoDB console and choose **Explore table items**.)

### Look at the logs

In the CloudWatch console, open **Log groups**. The two function log groups (their names start with `UserProfile-{Language}-FavouritesFunction` and `UserProfile-{Language}-AddressesFunction`) each have a JSON line from Powertools: `Saved a favourite` and `Saved an address`. The access log has one line per request, with an empty `integrationError`.

### The lab check

This task's **Check** does what the workshop's integration tests do: it sends an address and a favourite for a user of its own, waits for both to appear in the table, then deletes them. Press **Check**.
