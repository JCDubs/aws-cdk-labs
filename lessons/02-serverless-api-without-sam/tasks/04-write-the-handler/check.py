from labkit.checks import fail, run

ROUTES = ("PUT /items", "GET /items", "GET /items/{id}", "DELETE /items/{id}")


@run
def check(ctx):
    ctx.project_exists()
    path = "functions/items.py" if ctx.language == "python" else "functions/items.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create the functions folder and the file, as the instructions show.")
    missing = [route for route in ROUTES if f'"{route}"' not in source]
    if missing:
        fail(f"Your handler doesn't handle {', '.join(missing)} yet. Add a branch for each route the API will have.")
    if "TABLE_NAME" not in source:
        fail("Read the table's name from the TABLE_NAME environment variable, rather than writing it into the code.")
    if ctx.language == "python":
        venv = ctx.workspace / ".venv"
        for package in ("boto3", "aws_lambda_powertools"):
            if not list(venv.glob(f"**/site-packages/{package}")):
                fail(
                    "Install the handler's libraries: `pip install boto3 aws-lambda-powertools`, with the .venv active."
                )
        if "aws-lambda-powertools" not in ctx.read("requirements-dev.txt"):
            fail("Add boto3 and aws-lambda-powertools to requirements-dev.txt, so the next person gets them too.")
    else:
        for package in ("@aws-lambda-powertools/logger", "@aws-sdk/lib-dynamodb", "esbuild", "@types/aws-lambda"):
            if not (ctx.workspace / "node_modules" / package).is_dir():
                fail(f"{package} isn't installed yet. Run the two `npm install` commands from the instructions.")
    return "Your handler covers all four routes and reads the table name from its environment."
