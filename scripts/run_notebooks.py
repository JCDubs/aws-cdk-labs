"""Run lesson notebooks headless, as CI does.

  uv run python scripts/run_notebooks.py                 # every lesson, offline
  uv run python scripts/run_notebooks.py --mode full lessons/00-console-to-code

Modes:
  synth  skip cells tagged `needs-aws`: tests, cdk-nag and synthesis only, no AWS account
  full   run everything except cells tagged `local-only`: deploy, lab check, destroy

Executed copies are written to `build/notebooks/` so the committed notebooks stay
clean (no outputs).
"""

from __future__ import annotations

import argparse
import copy
import os
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from portal import launcher, lessons  # noqa: E402

SKIP_TAGS = {"synth": {"needs-aws", "local-only"}, "full": {"local-only"}}


def runnable(nb: nbformat.NotebookNode, mode: str) -> nbformat.NotebookNode:
    trimmed = copy.deepcopy(nb)
    skip = SKIP_TAGS[mode]
    trimmed.cells = [cell for cell in nb.cells if not skip & set(cell.get("metadata", {}).get("tags", []))]
    return trimmed


def run(notebook: Path, mode: str, timeout: int) -> bool:
    nb = runnable(nbformat.read(notebook, as_version=4), mode)
    out = REPO_ROOT / "build" / "notebooks" / notebook.parent.name / notebook.name
    out.parent.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=timeout, resources={"metadata": {"path": str(notebook.parent)}})
    print(f"--> {notebook.relative_to(REPO_ROOT)} ({mode}, {len(nb.cells)} cells)", flush=True)
    try:
        client.execute()
        ok = True
    except CellExecutionError as error:
        print(str(error)[-4000:], file=sys.stderr)
        ok = False
    nbformat.write(nb, out)
    print(f"    {'passed' if ok else 'FAILED'}; executed copy: {out.relative_to(REPO_ROOT)}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=Path, help="lesson directories or notebooks")
    parser.add_argument("--mode", choices=SKIP_TAGS, default="synth")
    parser.add_argument("--language", choices=lessons.LANGUAGES, action="append")
    parser.add_argument("--timeout", type=int, default=900, help="seconds per cell")
    args = parser.parse_args()

    launcher.configure_environment(argparse.Namespace(profile=None, region=None))
    launcher.install_deno_kernel()
    os.environ.setdefault("CI", "true")

    languages = args.language or list(lessons.LANGUAGES)
    targets: list[Path] = []
    for path in args.paths or [lesson.path for lesson in lessons.discover(REPO_ROOT)]:
        path = path.resolve()
        if path.suffix == ".ipynb":
            targets.append(path)
        else:
            targets += [path / f"{lang}.ipynb" for lang in languages if (path / f"{lang}.ipynb").is_file()]

    results = [run(target, args.mode, args.timeout) for target in targets]
    print(f"{sum(results)}/{len(results)} notebooks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
