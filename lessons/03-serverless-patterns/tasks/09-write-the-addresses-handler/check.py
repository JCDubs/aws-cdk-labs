from labkit.checks import fail, run

FIELDS = ("userId", "addressId", "line1", "city", "postcode")


@run
def check(ctx):
    ctx.project_exists()
    python = ctx.language == "python"
    path = "functions/addresses.py" if python else "functions/addresses.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create it in the functions folder, as the instructions show.")
    if "detail" not in source:
        fail("Read the address from the event's detail: EventBridge puts the request body there.")
    missing = [field for field in FIELDS if f'"{field}"' not in source]
    if missing:
        fail(f"Your handler doesn't look at {', '.join(missing)} yet. Check every field the address needs.")
    if "address#" not in source:
        fail('Save each address with an itemId that starts "address#", followed by the addressId.')
    if ("raise" if python else "throw") not in source:
        fail(
            "Raise an error when a field is missing, so Lambda retries the event and then sends it to the failure queue."
        )
    if "TABLE_NAME" not in source:
        fail("Read the table's name from the TABLE_NAME environment variable.")
    return "Your handler saves each address, and fails loudly when one is incomplete."
