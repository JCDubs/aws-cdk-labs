## Break it on purpose

You built the failure handling. Now watch it work. Send a favourite with no `propertyId`:

```bash
curl -i -X POST -H "Content-Type: application/json" -d '{"userId": "broken"}' "${API}favourites"
```

(If you've closed the terminal since the last task, set `API` again first.)

The API answers `HTTP/2 200`: it accepted the request, because it doesn't look inside the message. That's the trade you made by going asynchronous. Here's what happens next:

1. Lambda passes the message to your handler, which raises an error for it. The batch utility reports it as failed.
2. SQS hides it for the visibility timeout (60 seconds), then makes it visible again, and Lambda tries again.
3. After the third receive, SQS moves it to the favourites **failure queue**.
4. Within a minute or so, the failure queue's **alarm** goes to `In alarm`.

So it takes about **three minutes**. While you wait, send a good favourite too:

```bash
curl -X POST -H "Content-Type: application/json" -d '{"userId": "user-1", "propertyId": "property-2"}' "${API}favourites"
```

It's saved straight away, as the `query` from the last task shows: one broken message doesn't hold up the rest.

### Watch it land

- **The function's log group** shows the error three times, about a minute apart.
- **SQS console:** open the queue whose name contains `FavouritesFailures`. **Send and receive messages**, then **Poll for messages**, shows your broken message, exactly as it was sent. (Polling hides it again for a short time; that's fine.)
- **CloudWatch console:** under **Alarms**, the alarm for that queue changes to **In alarm**.

In a real service, you'd hook the alarm up to a notification (an SNS topic, a chat channel or a ticket). Then someone fixes the cause, and sends the messages back to the main queue with the SQS console's **Start DLQ redrive**.

The addresses side works the same way. To see it, send an address with no `city`: Lambda tries it three times (the first try and two retries, a minute or two apart), then sends a record to the `FailedAddresses` queue, with the event and the error.

Once three minutes have passed, press **Check**: it looks for your broken message in the failure queue.
