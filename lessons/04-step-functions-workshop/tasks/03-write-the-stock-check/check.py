import json
import os
import subprocess
import sys

from labkit.checks import REPO_ROOT, fail, run

# Call the learner's handler with three orders, and report what came back or what it threw
PYTHON_HARNESS = """
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("check_stock", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
for event in json.loads(sys.argv[2]):
    try:
        print(json.dumps({"result": module.handler(event, None)}))
    except Exception as error:
        print(json.dumps({"error": type(error).__name__}))
"""

TYPESCRIPT_HARNESS = """
const { handler } = await import(Deno.args[0]);
for (const event of JSON.parse(Deno.args[1])) {
  try {
    console.log(JSON.stringify({ result: await handler(event) }));
  } catch (error) {
    console.log(JSON.stringify({ error: error.name }));
  }
}
"""

EVENTS = [
    {"sku": "WIDGET", "quantity": 2},
    {"sku": "GADGET", "quantity": 50},
    {"sku": "FLAKY", "quantity": 1},
]


@run
def check(ctx):
    ctx.project_exists()
    if ctx.language == "python":
        path = ctx.workspace / "functions" / "check_stock.py"
        command = [sys.executable, "-c", PYTHON_HARNESS, str(path), json.dumps(EVENTS)]
    else:
        path = ctx.workspace / "functions" / "check-stock.ts"
        deno = REPO_ROOT / "node_modules" / ".bin" / ("deno.exe" if os.name == "nt" else "deno")
        harness = ctx.workspace / ".labs" / "call-check-stock.ts"
        harness.parent.mkdir(exist_ok=True)
        harness.write_text(TYPESCRIPT_HARNESS, encoding="utf-8")
        command = [str(deno), "run", "--no-check", "--allow-read", str(harness), path.as_uri(), json.dumps(EVENTS)]
    if not path.is_file():
        fail(
            f"There's no {path.relative_to(ctx.workspace).as_posix()} yet. Create it with the handler from the instructions."
        )
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    lines = [line for line in result.stdout.splitlines() if line.startswith("{")]
    if result.returncode != 0 or len(lines) != len(EVENTS):
        print(result.stdout + result.stderr)
        fail("Your handler didn't run. The output above shows the error.")
    widget, gadget, flaky = (json.loads(line) for line in lines)
    if "result" not in widget:
        fail(f"2 WIDGET are in stock, but your handler threw {widget['error']}. It should return the item.")
    if gadget.get("error") != "OutOfStock":
        fail(f"50 GADGET aren't in stock: your handler should throw an OutOfStock error, but gave {gadget}.")
    if flaky.get("error") != "StockServiceUnavailable":
        fail(f"For the FLAKY item, your handler should throw a StockServiceUnavailable error, but gave {flaky}.")
    return "Your stock check returns items in stock, and throws OutOfStock and StockServiceUnavailable by name."
