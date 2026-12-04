# AWS CDK Labs (public)

Public lessons that mirror AWS labs with the AWS CDK and CI instead of console clicks. One directory per lesson under `lessons/`, each with `lesson.json`, `README.md`, `python.ipynb` and `typescript.ipynb`.

- Follow `docs/lesson-standard.md` for every lesson. Lesson 0 (`lessons/00-console-to-code`) is the reference implementation.
- British English, second person, short sentences. No invented experiences, figures or quotes.
- Never put credentials, account IDs or personal details in notebooks, outputs or docs. Commit notebooks without outputs.
- The Python and TypeScript notebooks must stay in step: same sections, headings, stacks and explanations.
- `./start.sh` runs the site locally. `portal/` is a JupyterLab server extension; `labkit/` holds the helpers both languages import.
- Before committing, run: `uv run ruff check . && uv run ruff format --check . && npx deno fmt && git diff --exit-code && npx deno lint && uv run python scripts/check_lessons.py && uv run pytest && uv run python scripts/run_notebooks.py`.
- This repo is public. Lesson ideas and the backlog live elsewhere and are not copied here.
