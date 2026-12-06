from labkit.checks import fail, run


@run
def check(ctx):
    ctx.project_exists()
    python = ctx.language == "python"
    path = "functions/favourites.py" if python else "functions/favourites.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create the functions folder and the file, as the instructions show.")
    batch = "process_partial_response" if python else "processPartialResponse"
    if batch not in source or "BatchProcessor" not in source:
        fail(
            f"Process the messages with Powertools' BatchProcessor and {batch}, so one bad message doesn't fail the batch."
        )
    if "TABLE_NAME" not in source:
        fail("Read the table's name from the TABLE_NAME environment variable, rather than writing it into the code.")
    if "favourite#" not in source:
        fail('Save each favourite with an itemId that starts "favourite#", followed by the propertyId.')
    if ("raise" if python else "throw") not in source:
        fail("Fail a message that has no userId or propertyId by raising an error, so it's retried and then set aside.")
    if python:
        venv = ctx.workspace / ".venv"
        for package in ("boto3", "aws_lambda_powertools"):
            if not list(venv.glob(f"**/site-packages/{package}")):
                fail(
                    "Install the handler's libraries: `pip install boto3 aws-lambda-powertools`, with the .venv active."
                )
        if "aws-lambda-powertools" not in ctx.read("requirements-dev.txt"):
            fail("Add boto3 and aws-lambda-powertools to requirements-dev.txt, so the next person gets them too.")
    else:
        for package in (
            "@aws-lambda-powertools/batch",
            "@aws-lambda-powertools/logger",
            "@aws-sdk/lib-dynamodb",
            "esbuild",
            "@types/aws-lambda",
        ):
            if not (ctx.workspace / "node_modules" / package).is_dir():
                fail(f"{package} isn't installed yet. Run the `npm install` commands from the instructions.")
    return "Your handler saves each favourite, and reports only the messages that failed."
