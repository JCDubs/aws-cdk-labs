# The lesson standard

Every lesson in this repo follows these rules. They keep the lessons consistent for learners, make them checkable in CI, and let a later lesson assume what an earlier one taught. Lesson 0 is the reference implementation: copy its shape.

## 1. A lesson mirrors a real AWS lab

- Name the AWS lab, workshop or tutorial it mirrors in `lesson.json` (`sourceLabs`, with URLs) and in the first notebook cell.
- Re-read the source lab before writing. The lesson must reach **the same end result** the lab asks learners to verify, and say clearly where it differs and why (usually a table in the first cell).
- Link to AWS content; never copy it.

## 2. Files

```text
lessons/<NN>-<slug>/
  lesson.json        # required, see below
  README.md          # required, see section 3
  python.ipynb       # required, kernel "python3"
  typescript.ipynb   # required, kernel "deno"
  images/            # optional, referenced from README.md
  <other files>      # optional, e.g. Lambda source the notebooks bundle
```

- Start a lesson with `uv run python scripts/new_lesson.py <number> <slug> --title "..." --track "..."`. It creates this layout with the standard opening and closing cells.
- `NN` is the backlog number, zero-padded (`07-eventbridge-in-cdk`). The slug is lower-case words joined by hyphens.
- Notebooks are committed **without outputs** (`scripts/check_lessons.py` enforces this).
- Everything generated goes under the lesson's `cdk.out/` directory, which git ignores: assemblies in `cdk.out/<language>[-<purpose>]` and stack outputs in `cdk.out/outputs-<language>.json`, so the two notebooks never collide.

`lesson.json`:

```json
{
  "number": 0,
  "emoji": "🧰",
  "title": "Title in Title Case",
  "track": "Foundations | Serverless | Event-driven | AI on AWS",
  "difficulty": "Beginner | Intermediate | Advanced",
  "duration": "60-90 min",
  "summary": "One or two sentences for the lesson card.",
  "outcomes": ["What the learner can do afterwards", "..."],
  "services": ["AWS services and the main CDK constructs"],
  "sourceLabs": [{ "title": "...", "url": "https://..." }],
  "prerequisites": ["00-console-to-code"],
  "status": "draft | ready"
}
```

A lesson is `draft` until it has been run end to end against a real account (`--mode full`) and reviewed.

## 3. README.md

Sections, in this order: **What you'll build**, **How the lesson is laid out** (a table of notebook sections, marking which need AWS), **Before you start** (prerequisite lessons and anything beyond the repo's list), **Run it**, **Cost and clean-up**, **Next**. Write in British English, second person, short sentences.

## 4. Notebooks

- **Same lesson, two languages.** Python and TypeScript notebooks have the same sections, headings, stacks, construct IDs and explanations. Only the code (and language-specific notes) differ. Stack names end in `-Python` / `-TypeScript` so both can be deployed at once.
- **First cells:** title and the lab comparison table, then "Before you start" (credentials), then imports.
- **Credentials:** never ask for or handle keys. Call `labkit.whoami()` / `whoami()` in the first AWS section.
- **Define the app in cells**, synthesise with `app.synth()` into `cdk.out/<language>`, and deploy that assembly with `labkit.cdk(..., app=...)`. Pass `context=labkit.recommended_context()` to every `App`. Keep stacks environment-agnostic.
- **Tests:** assertion tests with `Template.from_stack` / `Template.fromStack` on the resources that matter, before any deploy.
- **cdk-nag:** register `AwsSolutionsChecks` through `Validations.of(app).add_plugins(...)` (cdk-nag v3). Fix findings properly; acknowledge the rest with `Validations.of(construct).acknowledge(...)` and a specific reason. Never acknowledge at app level.
- **Lab check:** an automated check of the lab's expected result that raises/throws on failure. It runs after deploy and again after any change.
- **Clean-up:** the last AWS section destroys everything the lesson deployed. Explain any `RemovalPolicy` choices.
- **Tags:** tag every cell that calls AWS `needs-aws`. Tag cells that must never run in CI (IAM trust changes, anything interactive) `local-only` as well.
- **Offline first:** with `needs-aws` cells skipped, the notebook must still run top to bottom (that's the `ci` workflow).
- `--require-approval never` and `destroy --force` are fine in notebooks, because a notebook can't answer prompts; say so the first time.
- Lambda runtimes: the newest *generally available* runtime. If cdk-nag's L1 rule wants a preview runtime, acknowledge it with that reason.
- Use CDK L2 constructs where they exist. If only an alpha module or L1 `Cfn*` resource exists, say so in the notebook.

## 5. Checks

Before opening a pull request:

```bash
uv run python scripts/check_lessons.py          # structure, metadata, no outputs
uv run ruff check .                             # Python, notebooks included
npx deno fmt && npx deno lint                   # TypeScript helpers and notebooks
uv run pytest                                   # portal tests
uv run python scripts/run_notebooks.py lessons/<NN>-<slug>   # offline run, both languages
```

And, when you have an AWS sandbox: `uv run python scripts/run_notebooks.py --mode full lessons/<NN>-<slug>`.
