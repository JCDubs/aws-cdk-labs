# AWS CDK Labs (public)

Public lessons that mirror AWS labs with the AWS CDK and CI instead of console clicks. The learner writes the code in a local lab page (tasks along the top; the lesson overview, then each task's instructions and Check, on the left; file explorer, editor and terminal on the right). One directory per lesson under `lessons/`, each with `lesson.json`, `README.md` and `tasks/<NN>-<slug>/` (task.json, instructions.md, check.py, solution/). Learners start from an empty folder and create the project with `cdk init`; they type every command in the lab's terminal.

- Follow `docs/lesson-standard.md` for every lesson. Lesson 0 (`lessons/00-console-to-code`) is the reference implementation.
- British English, second person, short sentences. No invented experiences, figures or quotes.
- Never put credentials, account IDs or personal details in lessons, solutions or docs.
- Python and TypeScript must stay in step: same tasks, stacks and explanations. Checks inspect synthesised templates and deployed resources, so one check serves both languages.
- `./start.sh` runs the site locally. `portal/` is the Starlette app and launcher; `labkit/checks.py` holds the check helpers.
- `desktop/` is the Electron app: a setup screen that installs missing tools into the app's folder, then the same server in a window. Its installers are built by `.github/workflows/desktop.yml`; see `desktop/README.md`. Anything the server or checks need from the repo's `node_modules` must also work from the app (tools on PATH, editor files in `vendor/`).
- Before committing, run: `uv run ruff check . && uv run ruff format --check . && npx deno fmt --check && npx deno lint && uv run python scripts/check_lessons.py && uv run pytest && uv run python scripts/run_lessons.py`.
- This repo is public. Lesson ideas and the backlog live elsewhere and are not copied here.
