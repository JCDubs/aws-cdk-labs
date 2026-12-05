## Call your function

The AWS tutorial finishes by asking you to `curl` the URL and look for `"Hello World!"`.

Copy the URL from the deploy output and call it from the terminal:

```bash
curl https://<your-id>.lambda-url.<region>.on.aws/
```

(In Windows PowerShell, type `curl.exe` so you get the real curl.) You can also open the URL in a new browser tab.

You should see `"Hello World!"`, with the quotes, because the body is a JSON-encoded string.

This task's **Check** is a **lab check**: code that calls your URL and fails loudly if the answer is wrong. Every lesson ends with one, because a test of the template can't prove the deployed thing works, and a lab check can. Press **Check**.
