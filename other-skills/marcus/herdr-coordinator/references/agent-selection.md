# Agent selection

Use this reference during [step 3](../SKILL.md#3-choose-the-agent) when you assign roles and start arguments in the task table, convert a user-specified model, split frontend and backend work, or configure helper tabs.

## Priority rules

Use the first rule that applies:

1. The user gave a kind, model, or effort for this task: use it.
2. The user gave one for all the work (for example "all Opus" or "all Codex this time"): use it.
3. Otherwise, use the role of the task from the role table below. Do not ask the user which models to use.

The kind and model of the coordinator do not change the kind of the workers.

## User-specified models

The user can give a model in words, as `<role> <kind> <model> [effort]` (for example "develop codex gpt-6.3-astra"). Turn it into start arguments with the kind table below.

- If the user gives no effort, use the effort of the role (for example `high` for `core-develop`, `xhigh` for `develop`) in the effort argument of the kind: `--effort` for `claude`, `model_reasoning_effort` for `codex`, `--thinking` for `pi`. For `agy`, the model ID holds the effort: use the ID that ends with the effort of the role (for example `gemini-4-neon-xhigh` for `develop`).
- Before you write it, find the model in the model list of its kind. If it is not there, do not use a near model: ask the user to check the model name.
- Write each model that the user gave in the decision table. All later tasks use it.

## Role matching order

Find the role of a task. Take the first match from the top:

- **Bug reviewer**: the bug review of step 7.
- **plan**: discuss requirements, find the cause of a problem (for example a bug with an unknown cause), write a technical plan or a design document, research (a task that opens web pages, fetches documents, or reads many sources), and an exploration of code for the split (step 1).
- **design**: visual design and prototypes, and a UI review (judge the design from screenshots).
- **ui-develop**: UI code (see [What is UI code](#what-is-ui-code) below).
- **core-develop**: a hard change or a refactor, for example a change to a shared interface, or a change across many modules.
- **develop**: all other code. This includes backend code, scripts, and CI.
- **verify**: verification after the work is done (tests, E2E, screenshots, tests on a device).
- **chore**: chores, such as releases and disk cleanup.
- **Worker**: all other work, for example simple work where the task file gives the commands: monitor something, run commands, and report the output.

### On-demand roles (`advisor` and `review`)

The **advisor** and **review** roles are not in the list above. Start them only in these cases:

- **advisor**: when you must make a hard decision: a split with no clear answer, a blocked task with more than one way out, or an objection from a worker to your decision. Dispatch it as a read-only task (step 5). The task file gives the question, the options, what to read, and the result file. The advisor does not edit files. You decide, and you write the advice and the decision in the decision table.
- **review**: when you are not sure of a result after step 7, for example the two reviews do not agree, or the evidence is not sufficient. Dispatch it as a read-only task on the same diff.

## Role table

| Role | Purpose | Start arguments |
| --- | --- | --- |
| Coordinator | Talk with the user; plan and track work | This session. Recommended: Sonnet with the default effort. The user starts it, and this skill pins no model. |
| plan | Discuss requirements, find causes, write technical plans | `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=high` |
| design | Do visual design and prototypes | `--kind claude`, `--model opus --effort xhigh` |
| advisor | Advise the coordinator; read only, no edits | `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=high` |
| develop | Write code | `--kind claude`, `--model sonnet --effort xhigh` |
| ui-develop | Write UI | `--kind claude`, `--model opus --effort high` |
| core-develop | Make hard changes and refactor | `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=high` |
| review | Review code again when the result is uncertain | `--kind claude`, `--model opus --effort high` |
| verify | Verify after the work is done | `--kind agy`, `--model gemini-helium-high` |
| chore | Do chores, such as releases and disk cleanup | `--kind claude`, `--model sonnet --effort high` |
| Worker | Any worker with no assigned role | `--kind claude`, `--model sonnet` (the default effort: no `--effort`) |
| Bug reviewer | The bug review of step 7 | `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=medium` |

## Kinds and start arguments

| Kind | Model and effort | Example | Model list | Permission flag |
| --- | --- | --- | --- | --- |
| `claude` | `--model <alias or id> --effort <level>` | `--model sonnet --effort xhigh` | the aliases `opus`, `sonnet`, `haiku`, `fable` | `--permission-mode bypassPermissions` |
| `codex` | `-m <model> -c model_reasoning_effort=<level>` | `-m gpt-6.3-astra -c model_reasoning_effort=medium` | `codex debug models \| jq -r '.models[].slug'` (the full output is about 800 KB) | `--dangerously-bypass-approvals-and-sandbox` |
| `pi` | `--model <provider>/<id> --thinking <level>` | `--model openai-codex/gpt-6.2-astra --thinking medium` | `pi --list-models <search>` | `--approve` (Pi asks no tool permissions; this trusts the project files) |
| `agy` | `--model <id>`; the ID holds the effort, and agy ignores `--effort` for it | `--model gemini-4-hydrogen-high` | `agy models` | `--dangerously-skip-permissions` |

- Add the permission flag of the kind to the start arguments of every worker, reviewers included. Reason: a permission prompt stops a worker until you see it, and the user decided that workers run without prompts. The coordinator keeps its own permission mode. A folder trust dialog can still open: handle it as in step 5.
- Pass the model and the effort explicitly, except for the `Worker` role (the default effort) and the account default, so that a worker does not depend on the settings of the machine.
- Pi on Windows (Herdr 0.9.5): the first prompt can stay in the input box, and `dispatch.sh` exits 1. Send `herdr pane send-keys <pane id> Enter`, and check that the agent shows `working`.

## What is UI code

- **Yes (`ui-develop`)**: all code in the frontend. This includes pages and components, styles, interaction and animation, UI text, the design system and tokens, and also frontend state, the data layer, the API client, routing, build configuration, and tests. The UI layer of a native app is also frontend.
- **No**: the backend and server API, databases, scripts, CI and deployment, and the parts of a native app outside the UI layer.

If the work changes the frontend and the backend, split it at the interface. The first task is the backend and the interface (`develop`). After you accept it, the second task is the frontend (`ui-develop`), from the real interface (step 2: dispatch B after you accept A). If the change is too small to split, give all of it to the side where most of the change is.

## Helper tabs and unavailable kinds

- If a worker may open its own helper tabs, use step 3 to set their kind in the shared constraints.
- If the selected kind is not in `herdr agent start --help`, or its usage limit is reached, ask the user. Do not change to another kind yourself (the one exception is the bug reviewer fallback chain in [`references/review.md`](review.md)).
