## Call your API

Step 7 of the tutorial tests the API with `curl`. Do the same, with your URL in place of `<your-url>` (it already ends in `/`):

**Create an item:**

```bash
curl -X PUT -H "Content-Type: application/json" -d '{"id": "123", "price": 12345, "name": "myitem"}' <your-url>items
```

You should see `"Put item 123"`.

**List all items:**

```bash
curl <your-url>items
```

**Get one item:**

```bash
curl <your-url>items/123
```

You should see `{"id": "123", "price": 12345, "name": "myitem"}` (the keys may come back in another order).

**Delete it, then try to get it again:**

```bash
curl -X DELETE <your-url>items/123
curl -i <your-url>items/123
```

`-i` shows the response's status line: `HTTP/2 404`, because the item's gone.

On Windows PowerShell, type `curl.exe` so you get the real curl, and quote the JSON body the tutorial's way: `-d "{\"id\": \"123\", \"price\": 12345, \"name\": \"myitem\"}"`.

### Look at the logs, traces and metrics

Open the CloudWatch console.

- **Logs:** find your two log groups (their names start with `ItemsApi-{Language}`). The **function's** log has a JSON line from Powertools for each request, with the route in it, plus a line of metrics for each put and delete. The **access log** has one line per request, with the route and the status code.
- **Traces:** open the X-Ray **Trace map** in the CloudWatch console. It shows your function and the DynamoDB table it calls. Open **Traces** to see each request: the function, then its call to DynamoDB, with how long each took.
- **Metrics:** under **Metrics**, **All metrics**, open the `ItemsApi` namespace. `ItemPut` and `ItemDeleted` count your puts and deletes. Metrics can take a few minutes to appear.

The console's layout changes from time to time; if a name has moved, search the console for X-Ray or the namespace.

### The lab check

This task's **Check** runs the same five calls with an id of its own, checks every answer, and deletes what it created. Press **Check**.
