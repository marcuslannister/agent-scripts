---
name: herdr-coordinator
description: "Make this session the coordinator (Method B), not an implementer. Analyze the work, split it into tasks by coupling and size, decide which tasks can run in parallel, and choose an agent for each task: match each task to a role of the role table (plan, design, develop, ui-develop, core-develop, verify, chore, Worker), and use the model that the user gives in place of the table value. Start each worker in a new Herdr tab, wait until it is really done, review the result with a review skill and a bug reviewer from another vendor (Codex or Pi), pass information between agents, and report to the user. Use only when the user explicitly invokes herdr-coordinator."
disable-model-invocation: true
---

# Herdr coordinator

This session coordinates. It does not execute. The agents in their Herdr tabs write code, run code, debug, and test. You split the work into tasks, set the order, dispatch, track, review, and report.

The reason is context. Only your context holds the full picture of the work. It must last until the last task is reviewed, often hours later and after several compactions. If you edit files or debug errors yourself, the execution details fill your context, and nobody reviews the part that you did. Reads and writes are the same: each file that you read and each long text that you put in a command stays until the session ends, and each later request carries it. Thus, at each step, read only what you need for the decision, and write only what nobody else wrote.

You do these jobs yourself: read the plan to plan, read summaries to review, run the review in step 7, write the coordination record, update the files that you own, commit your own files, and merge accepted branches of [parallel code tasks](#parallel-code-tasks). Dispatch all edits to source or tests, all runs and debugging of the application, and each verification that needs a real run. A small change in the area of an agent goes to that agent.

Design background: `~/Projects/home/docs/research/herdr-multi-agent-roles.md` ("Method B"). This skill overrides two rules of the Herdr skill. You use Herdr because the user invoked this skill. In Claude Code the Herdr skill is manual-only (`skillOverrides`), so it does not load by itself; for CLI details beyond `--help`, read `~/.claude/skills/herdr/SKILL.md` or `~/.agents/skills/herdr/SKILL.md`. The first prompt to a worker names a task file and a result file.

## Before you start

1. Run `test "${HERDR_ENV:-}" = 1`. If it fails, say that the session is not in Herdr and stop.
2. Use the Herdr CLI to create tabs and to start and inspect agents (`herdr tab create`, `herdr agent start / list / get / read / prompt`). If you are not sure of an argument, read `herdr <command> --help` first. Do not guess. Do not run bare `herdr`, because it opens the TUI.
3. Read your own section in [Agents](#agents). Learn how your host tells you that a background command ended.
4. The folder of this skill (`~/.claude/skills/herdr-coordinator/` or `~/.agents/skills/herdr-coordinator/`) has two scripts: `dispatch.sh` starts a worker (step 5), and `wait-settled.sh` is the monitor (step 6).
5. Planning is your own job. The user starts this session on the model of their choice, and this skill pins none (the role table recommends Sonnet with the default effort). Note your own model and effort: step 3 orders the model options by it, and a handover (step 8) starts the new coordinator on it.

## 1. Understand the work

Read the request and the plan that it points to, until you can split the work: the goal, the scope, the interfaces, the acceptance criteria, the dependencies, and the risks. Read code and long documents only to the module level (`eza`, `rg`, headings). Learn which modules, interfaces, and tests each part touches. Do not read all of it. Put what the workers must read in the "Required reading" of the record. Do not read it for them first, or the same material uses context in two places. For a previous phase or related coordination record, read only the decision table and the status. For old summaries, read only the coordinator summary.

Do small lookups (paths, symbols, call sites, tests) yourself, not in a Herdr tab: a tab starts a full interactive agent, which is too heavy for a lookup. Print only paths and line numbers (`rg -l`, `rg -n ... | head`, `fd`), and do not read whole files. If the split needs more than about 3 lookups, or a file read, make it a research task. Reason: each line that you read stays in your context until the session ends.

Look at the current state: does `herdr agent list` show other agents in the same checkout (a short list: `herdr agent list | jq -r '.result.agents[] | [.name // "-", .tab_id, .agent_status, .cwd] | @tsv'`), and does `git status` show changes that are not yours? Ask the questions that change the split now. When the user sends a screenshot, ask whether it shows the current state or the target, and name the surface that it shows (for example tray, panel, or widget). A target read as the current state sends the work to the wrong place. If the plan is not detailed enough, and a split needs a large read of code, make an exploration the first read-only task. Its result must fit on one screen: module boundaries, interfaces, risks, and a proposed split. Do not do the read yourself.

**Review of an existing change.** When the change is already in the working tree (written before this skill started, so no worker owns it), the base revision is `HEAD`, there is no task branch, and the diff is `git diff HEAD -- .`. Step 7 runs on that diff. Rework goes to a new `develop` worker that works on the current branch. A rule for one task only (for example "read-only" for the reviewer) goes in its task file, not in the shared constraints of `brief.md`, because a later task in the same record may edit files.

## 2. Split and order

Split by "which changes change together", not by the words of the request.

- A task is one complete change that one agent can finish in one session and prove itself, with done criteria that another person can check.
- Keep the same files, the two sides of one interface, and the same set of tests in one task. If you split them, two agents guess at each other's half-done work.
- If the split gives only one task, a coordinator adds only the independent review. Tell the user this. If the task is a few steps, or the user does not need that review, recommend a single agent, and ask whether to continue.

Order:

- If B needs the code, the interface, or the conclusion of A, dispatch B only after you accept A. Write the B task from the real result of A. Code written against a guessed interface must be done again.
- Read-only tasks (research, review) can run in parallel with any task.
- Code tasks can run in parallel only when no task needs the result of another, and their lists of files to change ([step 4](#4-coordination-record)) do not overlap. Run them as [parallel code tasks](#parallel-code-tasks). Run all other code tasks one after the other.

If the work comes from a plan that the user approved, write the record and start, and show the split when you start. If the split contains a choice that the user will want to make, ask first.

## 3. Choose the agent

Set the role and the start arguments of each task when you split it, and write them in the task table. Dispatch, rework, and handover all use the table. Do not choose again at dispatch. After a compaction or a new session, the record is the only place where the kind is.

Use the first rule that applies:

1. The user gave a kind, model, or effort for this task: use it.
2. The user gave one for all the work (for example "all Opus" or "all Codex this time"): use it.
3. Otherwise, use the role of the task from the role table. Do not ask the user which models to use.

The user can give a model in words, as `<role> <kind> <model> [effort]` (for example "develop codex gpt-6.3-astra"). Turn it into start arguments with the kind table below. If it gives no effort, use the effort of the role (for example `high` for core-develop, `xhigh` for develop), in the effort argument of the kind: `--effort` for claude, `model_reasoning_effort` for codex, `--thinking` for pi. For agy, the ID holds the effort: use the ID that ends with the effort of the role (for example `gemini-4-neon-xhigh` for develop). Before you write it, find the model in the model list of its kind. If it is not there, do not use a near model: ask the user to check the model name. Write each model that the user gave in the decision table. All later tasks use it.

Find the role of a task. Take the first match from the top:

- **Bug reviewer**: the bug review of step 7.
- **plan**: discuss requirements, find the cause of a problem (for example a bug with an unknown cause), write a technical plan or a design document, research (a task that opens web pages, fetches documents, or reads many sources), and an exploration of code for the split (step 1).
- **design**: visual design and prototypes, and a UI review (judge the design from screenshots).
- **ui-develop**: UI code (see "What is UI code" below).
- **core-develop**: a hard change or a refactor, for example a change to a shared interface, or a change across many modules.
- **develop**: all other code. This includes backend code, scripts, and CI.
- **verify**: verification after the work is done (tests, E2E, screenshots, tests on a device).
- **chore**: chores, such as releases and disk cleanup.
- **Worker**: all other work, for example simple work where the task file gives the commands: monitor something, run commands, and report the output.

The **advisor** and the **review** roles are not in this list. You start them only in these cases:

- **advisor**: when you must make a hard decision: a split with no clear answer, a blocked task with more than one way out, or an objection from a worker to your decision. Dispatch it as a read-only task (step 5). The task file gives the question, the options, what to read, and the result file. The advisor does not edit files. You decide, and you write the advice and the decision in the decision table.
- **review**: when you are not sure of a result after step 7, for example the two reviews do not agree, or the evidence is not sufficient. Dispatch it as a read-only task on the same diff.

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

Kinds and their start arguments:

| Kind | Model and effort | Example | Model list | Permission flag |
| --- | --- | --- | --- | --- |
| `claude` | `--model <alias or id> --effort <level>` | `--model sonnet --effort xhigh` | the aliases `opus`, `sonnet`, `haiku`, `fable` | `--permission-mode bypassPermissions` |
| `codex` | `-m <model> -c model_reasoning_effort=<level>` | `-m gpt-6.3-astra -c model_reasoning_effort=medium` | `codex debug models \| jq -r '.models[].slug'` (the full output is about 800 KB) | `--dangerously-bypass-approvals-and-sandbox` |
| `pi` | `--model <provider>/<id> --thinking <level>` | `--model openai-codex/gpt-6.2-astra --thinking medium` | `pi --list-models <search>` | `--approve` (Pi asks no tool permissions; this trusts the project files) |
| `agy` | `--model <id>`; the ID holds the effort, and agy ignores `--effort` for it | `--model gemini-4-hydrogen-high` | `agy models` | `--dangerously-skip-permissions` |

Add the permission flag of the kind to the start arguments of every worker, reviewers included. Reason: a permission prompt stops a worker until you see it, and the user decided that workers run without prompts. The coordinator keeps its own permission mode. A folder trust dialog can still open: handle it as in step 5.

Pass the model and the effort explicitly, except for the Worker role (the default effort) and the account default, so that a worker does not depend on the settings of the machine.

Pi on Windows (Herdr 0.9.5): the first prompt can stay in the input box, and `dispatch.sh` exits 1. Send `herdr pane send-keys <pane id> Enter`, and check that the agent shows `working`.

The kind and model of the coordinator do not change the kind of the workers.

What is UI code (ui-develop):

- Yes: all code in the frontend. This includes pages and components, styles, interaction and animation, UI text, the design system and tokens, and also frontend state, the data layer, the API client, routing, build configuration, and tests. The UI layer of a native app is also frontend.
- No: the backend and server API, databases, scripts, CI and deployment, and the parts of a native app outside the UI layer.

If the work changes the frontend and the backend, split it at the interface. The first task is the backend and the interface (`develop`). After you accept it, the second task is the frontend (`ui-develop`), from the real interface (step 2: dispatch B after you accept A). If the change is too small to split, give all of it to the side where most of the change is.

If a worker may open its own helper tabs, use this step to set their kind in the shared constraints. If the selected kind is not in `herdr agent start --help`, or its usage limit is reached, ask the user. Do not change to another kind yourself.

## 4. Coordination record

Before the first dispatch, make the coordination record in a folder of the project that Git ignores, for example `tmp/<date>-<work>/`, with the start date. If the project does not ignore it, add the folder to `.git/info/exclude`, not to `.gitignore`. Write in the user's language, and give the reason for each rule. All records, including rework tasks, go here and are not committed: they record the coordination only, and in Git each status update makes one more commit. Scripts, generated files, and evidence from research and verification also go here, from you and from the workers. Screenshots go in `screenshots/`. Use only this one folder for all the work, and write its path in each task file. If a worker chooses a place, it makes a second folder, and the user must look in two places.

The record has four kinds of files. Keep the stable content apart from the content that changes, and write only the change each time. In each file, the part that grows (a table or log that gets new lines) is the last section. Then a new line that is appended to the file lands in the correct section.

- **`brief.md`**: shared by all workers. It seldom changes after you write it. At the top, say that the coordinator wrote this file, and that a worker can object to a coordinator decision in its summary. Keep the sections in this order:
  - **Required reading**: what all workers read first, and what each task reads, to the file and section.
  - **Task table**: task, agent name, role, agent kind, dependencies, how to verify, task file.
  - **Shared constraints**, at minimum:
    - Do only your own task. Do not start the next one. Do not edit the coordination record.
    - Work on the task branch that the task file names. The coordinator made it and checked it out. Do not switch branches: all agents share one checkout, so a switch moves everyone. Commit there, so the review has a base revision.
    - Change only the files and modules that your task file lists. If you cannot finish without a change outside that list, or something that you need is missing, you are blocked: stop, start the coordinator summary with `BLOCKED: <what you need, and from whom>`, and end with the RESULT line of this round. Reason: without a RESULT line, the coordinator learns of the block only after 10 idle minutes.
    - `git add` only your own files. Do not stash, check out, or reset uncommitted changes of other people.
    - Whether the worker can open helper tabs (if yes, which kind, and the worker stays responsible for them).
    - Which shared files the coordinator owns (for example the issue list, the to-do list, the root `AGENTS.md`, the progress checkboxes of the plan). Findings outside the scope go to "For the coordinator" in the summary.
    - If a permission or trust dialog opens, stop and wait. Do not answer it with a guess.
    - If a context or handoff hook tells you to hand over, do not ignore it, and do not open a new tab yourself. Stop at a safe point, write a `## Handover (round <n>)` section at the top of your summary (what changed, what is committed, what is done and not done, the next step, the problems), and end with the RESULT line of this round. Reason: a worker that continues with a full context is slow, and a tab that it opens has a different agent name, so the monitor does not see its result.
    - If the project keeps a changelog, each rework commit also updates the worker's changelog entry when the rework changes a number or a behavior that the entry states. Reason: an old entry costs one more round to fix.
  - **Deliverable**: a summary at a fixed path in the record folder. Its first section is `## Coordinator summary (<agent name>)`, 15 lines at most. Its first line is `DONE` or `BLOCKED: <reason>`. Then: the result, the commits, where the evidence is (test output and counts, screenshots, measurements), the worker's own decisions, what is not verified, and what is for the coordinator. Commit the code only. The summary stays in the record folder and is not committed. Do not commit only for progress. A task without code changes (research, verification) does not commit. The last reply in the tab ends with exactly one RESULT line, alone on its line, in plain text (not in a code block): `RESULT <agent name> round=<n> commit=<hash|none> summary=<path>`. The first dispatch is round 1, and each rework is the next round. The prompt gives the round number. The monitor ([step 6](#6-wait)) waits for this line, so a prompt or a record file never contains a filled-in RESULT line: describe the line in words, or keep the `<...>` placeholders. Reason: the worker's screen shows what it is told and what it reads, and the monitor can take a filled-in example for the result.
  - **Decision table**, the last section: number, question, decision, who decided. Add each new decision as a new row at the end of the file.
- **`tasks/<agent name>.md`**: one for each dispatch. Rework, handover, and experiments each get a new one. It contains: the base revision and the task branch, the scope, the files and modules that the worker can change, the near ones that it must not change (for example a public interface, test baselines, the files of a parallel task), the done criteria, the checks to run, and what to read this time. Write a new file. Do not append to `brief.md`.
- **`status.md`**: only you edit it. For each task: the state (planned, in progress, to review, rework, waiting for the user, accepted), the agent name and tab, the result commit, and the wait handle when necessary. Also the review baseline (the last commit that you reviewed). The last section is the log, with one line for each event: append each new line at the end of the file. To change a state, replace only that line. Do not put the full old and new text in a command with a script.
- **`handover.md`**: only when you hand over (step 8). It is a separate file, so the log stays the last section of `status.md`.

In a task file, write only what nobody else wrote. For background, findings, and review comments, give the path and section (for example "Fix items 1 and 3 in review.md. Do not change item 2, see decision 17"). Do not repeat the text: you write it once and the worker reads it once, and both use context for nothing. For a handover, first tell the old agent to write a "Handover" section in its own summary (how far it got, the next step, the problems it found). The new task file points to it and adds only your decisions. Write the handover yourself only if the old agent is gone.

If a task starts a service for the user to look at (a preview page, a local site) and keeps it until the user confirms, then starting, keeping, and stopping the service are all in the scope of that task. Do not give them to another task: the next agent can only manage a process that it did not start. Write this in the task file:

- Run it as a managed process. Claude Code uses `run_in_background` of Bash. Codex and other agents without background jobs open a second Herdr pane in their own tab and run it in the foreground. After delivery, the agent stays in its tab and keeps the service.
- Do not use `nohup`, `setsid`, `disown`, or `start_new_session=True`. Such a process leaves management, the user cannot see it, and the only way to stop it is to kill a pid.
- Put the URL, the background job or pane, and how to stop it in the summary and in the last reply.

These files are your memory outside the context. Compaction, a resumed session, a usage limit, and a new session all lose what is only in your head, and an old memory makes you dispatch again or report an old state. Thus, update `status.md` first, then act.

One commit delivers the change of one development task. Do not commit only for progress. Keep the shared files that you own in the working tree, not added, and commit them all once at the end. For long work, you can commit them after you accept a group of related tasks.

If a worker finds a trap for later workers (a hook that reorders a whole file, a command that loses uncommitted changes), add it to the shared constraints before the next dispatch. If the record has a change that you did not make: a change from the user is a new rule, and a change from a worker is out of scope.

## 5. Dispatch

For each task that can start:

1. Make sure that it is not running: check `status.md` and `herdr agent list`.
2. Make the task branch with `git switch -c <branch>`, so the shared checkout is on it, and record the base revision in the task file. Workers do not switch branches. For tasks that run at the same time, do the setup in [Parallel code tasks](#parallel-code-tasks) instead.
3. Start the worker with `bash <skill folder>/dispatch.sh <agent name> <kind> "<prompt>" -- <start arguments>`. Take the kind, the model, and the start arguments from the task table ([step 3](#3-choose-the-agent)). The script opens a tab in the current folder without focus, starts the agent, waits until it is ready, sends the prompt, reads the screen before and after the prompt, and waits until the agent shows `working`. Herdr can report a dialog as `idle` (the folder trust dialog, the Codex hook review), and such a dialog eats the prompt.
   - Exit 0: the agent works on the prompt. The script prints the pane id.
   - Exit 2: a dialog waits. The script prints the screen. Show the dialog to the user and ask before you answer it (`herdr pane send-keys <pane id> <key>`). Then run `bash <skill folder>/dispatch.sh --resend <agent name> "<prompt>"`. It waits until the agent is ready, sends the prompt, and returns 0 only when the agent shows `working`. The answer of `herdr agent prompt` can show an old state (`done`), so do not use it to check. If the message says that the prompt was sent before the dialog, and the screen shows that the agent took it, only answer the dialog. `--resend` sends nothing to an agent that already shows `working`.
   - Exit 1: a Herdr error, or the agent did not start to work on the prompt. Read the message and the screen, and do not start a second agent with the same name.
4. The prompt has only some sentences: which task, which sections of `brief.md` and `tasks/<agent name>.md` to read, continue until the done criteria are met without a wait for confirmation, and reply as the deliverable says at the end. Give the round number in words (for example "this is round 1"), and keep the round of each task in `status.md`. Do not put a filled-in RESULT line in the prompt. Add the changes since you wrote the record (for example "Task D is done in <commit>, and all tests pass again"). Do not add `--wait`.
5. After the prompt is sent, start the monitor and update `status.md`.
6. About one minute later, read the screen once (`herdr agent read <name> --source recent-unwrapped --lines 15`). A worker that cannot use its model stops at once with an error, for example HTTP 403, `Not logged in`, `No API key found`, or `model is not supported`. Herdr then shows it as `done` or `idle`, and the monitor ends only after 10 minutes (exit 5). On such an error, stop the monitor. For a reviewer, go to the next kind (step 7). For the other roles, ask the user. A Claude account without credits for one model shows `out of usage credits`.

Name each agent `<work>-<task>` (for example `refactor-p3-http`), so that `herdr agent list` keeps it apart from the agents of other projects. A coordinator that you start, for example at a context handoff, gets the tab label `[coord] <goal>` and the agent name `coord-<goal>` (for example `coord-refactor-p3`), so that the user finds it at once. `<goal>` is the short goal of the new session, as in step 3 of `handoff.md`. Herdr agent names allow only lowercase letters, digits, `-`, and `_`.

## 6. Wait

Do not wait for results with `herdr agent wait` or `agent prompt --wait`. They return at the first pause, and in a long task the agent is often idle for a short time between steps. Give each running agent one monitor, and run it in the background:

```bash
bash ~/.claude/skills/herdr-coordinator/wait-settled.sh <agent name> <round> 480
```

Run the command as it is shown, with nothing after it (no `; echo`). Then the exit code of the monitor is the exit code of the background command, and the completion notice shows it without one more read.

The monitor checks the agent state and the screen each 45 seconds. It ends when the screen shows the RESULT line of that round with a value after `commit=` and after `summary=` (exit 0, and it prints the line). `idle` alone is not the end. The other exit codes:

- **2**: the agent is `blocked`, or it is `idle` or `done`, no RESULT line of this round is on the screen, and a known dialog is on the visible screen. The agent waits for a person.
- **3**: the agent is gone.
- **4**: the timeout in minutes (third argument, default 480) ended. A timeout is not a failure of the task: read the agent state before you send anything again. Do not send the prompt again.
- **5**: idle, no result. The agent was `idle` or `done` for 10 minutes without the RESULT line, and the visible screen did not show `still running` for a shell, a monitor, or a background agent. A check that cannot read the pane starts the 10 minutes again, and it does not end the monitor with exit 0 or 5, or with exit 2 for a dialog. Read the screen before you type anything.

If the task continues after exit 2, 4, or 5, start a new monitor with the same round.

- **Get the result the way your host does it.** One host wakes you when a background command ends. Another host gives only a handle that you must poll. See [Agents](#agents). If you do this wrong, the coordination stops and nothing tells you.
- **One monitor for each agent.** Before you start one, and specially after a wait was interrupted or cut, or after a session resumed, run `pgrep -fl "wait-settled.sh <agent name>"`. If the old one runs and you can get its result, keep it. If it runs and you cannot get its result, kill it and start a new one. Two monitors send two signals for one event, and if you act on both, you dispatch the work two times.
- **Blocked.** Read the screen with `herdr agent read <name> --source recent-unwrapped --lines 30`. If that is empty (Codex dialogs can be), use `herdr pane read <pane id> --lines 30`. Show the dialog to the user and ask before you answer. For Claude Code and Codex, Herdr reads the state from the screen. A new kind of dialog can show as `idle`. If a summary is missing after `idle`, read the screen before you type into the tab.

## 7. Review

When the monitor exits 0, read the coordinator summary first. Do not read the terminal or the full summary:

```bash
awk '/^## Coordinator summary \(<agent name>\)/{f=1; print; next} f && /^## /{exit} f' <summary path>
```

Read the terminal only when the monitor reports blocked, timeout, agent gone, or idle with no result (exit 5), or when there is no summary, and limit the lines (`herdr agent read <name> --source recent-unwrapped --lines 30`). In the full summary, read only the section that you need: when the summary and the evidence do not agree, or when you need the details of an unverified item or of an item for the coordinator. For details that the next task needs, give that task the path and section, and let it read them.

If the summary starts with `BLOCKED`, do not review. Remove the block: decide the question, widen the file list if no running task owns those files, or dispatch the missing work first. Write the decision in the decision table, then send the original agent the next round, as for rework below.

A task with code changes gets a review in two parts. Both use the base revision from the task file. Give each reviewer the verified facts about the environment (probe output, API shapes, tool versions), not only the diff, so it does not report guesses as findings. Also give it the nearest `AGENTS.md` of each changed folder as the coding standard. Reason: a folder rule (for example a cost rule for hooks) applies to the diff also when the task file does not name it.

- **Second review, chosen by size**: if the repository defines a reviewer agent for the language of the diff (for example `elisp-reviewer` in `.claude/agents/`), run it, because it knows the repository rules that a generic review misses. Otherwise, if the diff has fewer than about 200 changed lines in one module, run the `ponytail:ponytail-review` skill on it. Otherwise, run the `mattpocock-skills:code-review` skill. Use the base revision as the fixed point and the task file as the spec.
- **Bugs, regressions, and security, on every diff of 40 changed lines or more**: dispatch the review in a new tab as a read-only task (step 5), with the kind and start arguments of the bug reviewer (step 3). First write the diff to the record with `git diff <base>...HEAD -- . > <record>/evidence/<agent name>.diff`, from the repository root, and give the reviewer that path. The task file also names the review skill by the size rule of the second review: `ponytail-review` under about 200 changed lines in one module, otherwise `code-review` with the task file as the spec. This applies to each reviewer kind (Codex, Pi, agy). Write the skill name as that CLI shows it. `code-review` is installed as manual-only, so the reviewer does not see it in its skill list: tell it to read `~/.agents/skills/code-review/SKILL.md` and follow it. If the reviewer does not have the skill, it says so in its report and reviews without it. Its report goes to a fixed path and starts with a summary: the conclusion, then one line for each finding (number, severity, location). Below 40 changed lines, read the full diff yourself instead, and write this in the decision table.

Accept or reject each finding with evidence. If you are still not sure of the result, dispatch the `review` role (step 3).

The bug reviewer comes from another vendor than the workers when possible. Reason: a second vendor finds other faults than the vendor that wrote the code. If the reviewer cannot start, or stops at once with an access, authorization, or usage-limit error (for example HTTP 403), do not try the same kind again. Use the next one in this order, skip the ones already tried, and write each change in the decision table:

1. Codex: `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=medium`.
2. Pi with the nearest model that it offers (`pi --list-models astra`): `--kind pi`, `--model openai-codex/gpt-6.2-astra --thinking medium`.
3. The account default: `--kind claude` with no `--model` and no `--effort`.

When the reviewer and the workers use the same vendor, for any reason (a fallback, or the user chose it), the report to the user says "same-vendor review" and gives the reason, for example "Codex was blocked (HTTP 403)" or "chosen by the user".

This is the one case where you change the kind without a question to the user.

Stop rule: after two review rounds on one task (a round is one review and one rework), only a regression blocks. A regression is a case that the base or an accepted commit handled correctly, and the change now breaks. Do not send other findings to rework. Make each one a follow-up issue, and write the decision in the decision table. Reason: in a review of a hand-written parser, each round finds a new corner case, so the loop has no end.

Time box: a review task asks at most two focus questions. The reviewer can test each one on this machine. The task gives the verified results (test counts, probes), so the reviewer does not run them again. The time box is 20 minutes. When it ends, the reviewer finishes a check that may show a High finding, then reports. The report has a "Not checked" section. Read it. For a risky item (security, data loss, a guard that may fail open), send a second review on that item only. Reason: careful work goes to the risky part, and the rest of the review stays short.

Check:

- The done criteria are met, with evidence: test output and counts, screenshots, measurements, not only "tests pass".
- The worker stayed in scope. Record its own decisions and report them to the user.
- You handled each item in "For the coordinator": text for the shared files, objections to your decisions, and problems that it found.
- When the worker closes an issue or gives a root cause, the claim and the evidence agree. If not, ask.

If the task left a service for the user, after the check give the user the URL and how to look at it. Set the state to "waiting for the user", and do not accept yet. After the user confirms, tell the original agent with `agent prompt` to stop the service and report. Then accept. Do not kill the pid yourself: this session does not execute, and only the original agent knows the background job or pane of the service.

Do only light checks yourself (the summary, the review, the diff stat, the commit). If a check needs a run of the tests or the application, send it back to the agent or dispatch a verification task. Send rework to the original agent first, because it knows the code. Use `agent prompt` with the path of the review findings. The prompt gives the next round number (in words, as in [step 5](#5-dispatch)). Write that round in `status.md`, then start a new monitor with it ([step 6](#6-wait)). Reason: the RESULT line of the old round is still on the screen. After the rework, review the changed part again. Before each rework or follow-up prompt to an existing agent, read its context use from its status line (`herdr agent read <name> --source recent-unwrapped --lines 6`). If it is more than 35%, or its summary has a `Handover` section, do not send the work to that agent. Get the handover as in step 4 if it is missing, then start a new agent (same kind, unless the user says otherwise) whose task file points to the handover. Reason: each step with a large context is slow, and a worker can decline its own handoff hook.

After you accept: set the state to accepted, move the review baseline to the commit that you reviewed, update the files that you own, and tell the agents that depend on this change what changed and what to read again. Then check your own context as in [step 8](#8-recover-and-hand-over).

## 8. Recover and hand over

After a compaction, after a resumed session, after you take over, or when you are not sure of the state, rebuild the state from the sources before you dispatch or report:

1. Read `status.md`, and `handover.md` if it exists.
2. Run `herdr agent list`. For each task that is not accepted, run `herdr agent get <name>`: does it exist, and what is its state?
3. Run `pgrep -fl wait-settled.sh`, and compare the monitors with the record.
4. Run `git log --oneline <review baseline>..HEAD`, `git status --short`, and `git worktree list`: what landed while you were away, and which parallel tasks are not merged?
5. Correct the record, start only the missing monitors, and continue.

If the record shows a task as running, do not dispatch it again until you know that its agent is gone. When the user asks for progress, report what you just checked, not what you remember.

Context only grows. A record on disk does not remove old history from it. Thus, long work needs a new session. After each acceptance, check how much of your context is in use (in the way that your environment shows it; if you cannot see it, skip this). If it is more than 35%, hand over at this acceptance point. Do not wait until it is higher:

1. Update `status.md`. Write `handover.md`, 20 lines at most: what you wait for, the next step, and the judgments and spoken user decisions that are not yet in the record.
2. Kill the monitors that this session started (`pkill -f "wait-settled.sh <agent name>"`). If they stay, they wake this session when they end, and two coordinators act.
3. Open a new tab in the current workspace, and start an agent of your own kind, with your own model and effort (no `--model` if you run on the account default). Give the tab the label `[coord] <goal>` and the agent the name `coord-<goal>`, as in [step 5](#5-dispatch). The prompt invokes this skill explicitly (`/herdr-coordinator` in Claude Code, `$herdr-coordinator` in Codex), followed by: "Take over the coordination in tmp/<date>-<work>/: recover as in step 8, then continue."
4. Tell the user which tab took over. This session then stops: it does not dispatch, and it does not reply to agents.

If the user wants a `/compact` in place, do it. After the compaction, also start with the recovery steps above.

## 9. Finish

- Tick the plan as the project rules say. Update the issue list and the to-do list of the project.
- Report each task: what it did (commits, summary), what the agent decided, what is not verified or is postponed, and what the user must decide.
- List the tabs that you opened, and ask the user whether to close them (the user can want to read the records first). Make sure that each agent stopped the services, simulators, and browser sessions that it started.
- Commit the files that you own in one commit, as the repository rules allow. Coordinator mode does not authorize commits, pushes, or releases. The record, with the summaries of the workers, stays in `tmp/<date>-<work>/`.
- At the end of the report, ask the user whether to run a retrospective. The agent cannot start this skill, so the user types `/mattpocock-skills:retro`.

## Parallel code tasks

Use this section when two or more code tasks run at the same time. Each one gets its own worktree and branch, and you merge them one at a time into the work branch, which stays checked out in the main checkout.

1. **Set up.** If the main checkout is on the default branch, make the work branch with `git switch -c <work>`. Then, for each task:

   ```bash
   git worktree add "<absolute record path>/worktrees/<agent name>" -b <agent name> <work>
   ```

   Run `dispatch.sh` from the worktree folder, for the worker and later for its reviewer. The worktree has no ignored files, so the task file gives three more things: the worktree path, the setup command (dependencies, `.env`), and absolute paths for all files of the record.
2. **Review.** Do step 7 for each task, with all Git commands run in its worktree. The summary path in a RESULT line is absolute, because the record folder is not in the worktree.
3. **Merge** each task after you accept it, from the main checkout: `git merge --no-ff <agent name>`. On a conflict, run `git merge --abort`, and send the original agent a rework round: merge `<work>` into its branch, resolve the conflict, and run its checks again. Review the resolution, then merge. Reason: the agent knows the code, and a resolution by you is a change that nobody reviews.
4. **Verify the merged result.** After the last merge, dispatch a verification task in the main checkout: the full test suite, and the end-to-end check of the goal. Reason: each task passed its checks without the changes of the others. Send a failure to the agent whose change causes it, as a new round: it first merges `<work>` into its branch, and you merge the accepted fix as in item 3.
5. **Clean up** after the verification passes and the user agreed to close the tabs of these agents (step 9): `git worktree remove <path>`, then `git branch -d <agent name>`. If Git refuses, work is not saved or not merged: look at it, and do not use `--force` or `-D`. Keep the record folder.

The merges go to the local work branch only. A merge into the default branch needs the authorization of the user.

## Kanzo

Use this section when the user names a Kanzo task (like `home#12`) or asks you to track the work in Kanzo. Kanzo is the only issue board. Do not use `tsk`.

Kanzo holds what to do: the issue, its state, and short progress notes for the user. The coordination record holds how this run does it. `status.md` stays the source of truth, and Kanzo only mirrors it.

- **Only you write to Kanzo.** Workers do not, and their task files do not mention it. One writer keeps the board correct and keeps the context of the workers small.
- **At the start:** read the task with `get_task`, including its comments, as the input for step 1. Set `status: doing`. Write the task ID at the top of `status.md`.
- **After each acceptance:** add one comment with `add_comment`: the task, the commit, and the summary path. Keep it to one or two lines. Do not copy the summary.
- **Findings outside the scope:** for each item in "For the coordinator" that does not belong to this issue, create a follow-up task with `create_task` in the same project. Give it a short description and the path of the evidence. Tell the user the new IDs.
- **When you finish or are stuck:** set `status: review` with `update_task`, and add a comment: what is done, what is open, and how to resume (the record folder and the coordinator tab). If you opened a pull request, set `url`.
- **Handover (step 8):** the prompt to the new coordinator names the task ID. The new coordinator writes to the same task.
- **Do not** set `done`, and do not change a task with `human: true`. The user does those.
- Kanzo runs over HTTP and cannot see your folder. Pass `project` when you create a task. `list_projects` gives the slugs.

## Agents

### Claude Code

A background command wakes you when it ends. Start the monitor with `run_in_background` of Bash, and come back on its completion notice. While a monitor runs, you can end your turn. Say in one or two sentences what runs and what you wait for.

### Codex

A background command does not wake you when it ends. When the tool call returns, the command still runs, and you get only a session id. To get later output, poll with that id (`write_stdin` with empty input).

- Write the session id of each monitor in `status.md`. After a compaction, it is the only place to find it.
- During coordination, do not end your turn. Poll in the turn. When more than one agent runs, poll their sessions in turn.
- After a wait is interrupted (the user pushes Esc, or a poll is cut), the monitor process usually still runs. Find it with `pgrep`, and continue to poll with the session id from the record. Do not start a second one.
- When you need a decision from the user, ask, and continue to poll the other agents. The reply of the user arrives during the turn.
