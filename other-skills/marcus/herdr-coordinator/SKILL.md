---
name: herdr-coordinator
description: "Make this session the coordinator (Method B), not an implementer. Analyze the work, split it into tasks by coupling and size, decide which tasks can run in parallel, and choose an agent for each task: match each task to a role of the role table (plan, design, develop, ui-develop, core-develop, verify, chore, Worker), and use the model that the user gives in place of the table value. Start each worker in a new Herdr tab, wait until it is really done, review the result with a review skill and a bug reviewer from another vendor (Codex or Pi), pass information between agents, and report to the user. Use only when the user explicitly invokes herdr-coordinator."
disable-model-invocation: true
---

# Herdr coordinator

This session coordinates. It does not execute. The agents in their Herdr tabs write code, run code, debug, and test. You split the work into tasks, set the order, dispatch, track, review, and report.

The reason is context. Only your context holds the full picture of the work. It must last until the last task is reviewed, often hours later and after several compactions. If you edit files or debug errors yourself, the execution details fill your context, and nobody reviews the part that you did. Reads and writes are the same: each file that you read and each long text that you put in a command stays until the session ends, and each later request carries it. Thus, at each step, read only what you need for the decision, and write only what nobody else wrote.

You do these jobs yourself: read the plan to plan, read summaries to review, run the review in step 7, write the coordination record, update the files that you own, commit your own files, and merge accepted branches of parallel code tasks ([`references/parallel.md`](references/parallel.md)). Dispatch all edits to source or tests, all runs and debugging of the application, and each verification that needs a real run. A small change in the area of an agent goes to that agent.

Design background: `~/Projects/home/docs/research/herdr-multi-agent-roles.md` ("Method B"). This skill overrides two rules of the Herdr skill. You use Herdr because the user invoked this skill. In Claude Code the Herdr skill is manual-only (`skillOverrides`), so it does not load by itself; for CLI details beyond `--help`, read `~/.claude/skills/herdr/SKILL.md` or `~/.agents/skills/herdr/SKILL.md`. The first prompt to a worker names a task file and a result file.

## Before you start

1. Run `test "${HERDR_ENV:-}" = 1`. If it fails, say that the session is not in Herdr and stop.
2. Use the Herdr CLI to create tabs and to start and inspect agents (`herdr tab create`, `herdr agent start / list / get / read / prompt`). If you are not sure of an argument, read `herdr <command> --help` first. Do not guess. Do not run bare `herdr`, because it opens the TUI.
3. Read your own host section in [`references/agents.md`](references/agents.md) (Claude Code, Codex, or Antigravity (`agy`)) to learn how your host delivers monitor results and handles the 1-minute screen check.
4. The folder of this skill (`~/.claude/skills/herdr-coordinator/` or `~/.agents/skills/herdr-coordinator/`) holds `dispatch.sh` (step 5), `wait-settled.sh` (step 6), and all `references/*.md` files linked below.
5. Planning is your own job. The user starts this session on the model of their choice, and this skill pins none (the role table recommends Sonnet with the default effort). Note your own model and effort: step 3 orders the model options by it, and a handover (step 8) starts the new coordinator on it.
6. **Kanzo**: if the user names a Kanzo task (like `home#12`) or asks you to track work in Kanzo, read [`references/kanzo.md`](references/kanzo.md) before step 1.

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
- Code tasks can run in parallel only when no task needs the result of another, and their lists of files to change (step 4) do not overlap. Run them with the worktree workflow in [`references/parallel.md`](references/parallel.md). Run all other code tasks one after the other.

If the work comes from a plan that the user approved, write the record and start, and show the split when you start. If the split contains a choice that the user will want to make, ask first.

## 3. Choose the agent

Set the role and the start arguments of each task when you split it, and write them in the task table. Dispatch, rework, and handover all use the table. Do not choose again at dispatch. After a compaction or a new session, the record is the only place where the kind is.

Priority: (1) use a kind, model, or effort that the user gave for this task; (2) otherwise use one that the user gave for all the work; (3) otherwise use the task's role from the role table without asking the user which models to use.

**Before writing the task table, converting a user-specified model, splitting frontend/backend work, or allowing helper tabs, read [`references/agent-selection.md`](references/agent-selection.md)** for the role matching order, role table, `advisor`/`review` triggers, kind/model/permission flags (`claude`, `codex`, `pi`, `agy`), UI code boundary (`ui-develop`), and platform caveats.

## 4. Coordination record

Before the first dispatch, create one Git-ignored record folder for all work, scripts, evidence, and `screenshots/` (for example `tmp/<date>-<work>/`, or `.git/info/exclude`, never `.gitignore`). Write in the user's language with the reason for each rule. Never commit the record.

The record has four files: `brief.md` (shared, stable), `tasks/<agent name>.md` (one per dispatch, rework, or handover), `status.md` (coordinator-only; update `status.md` first, then act), and `handover.md` (created only in step 8).

Core invariants:

- Put growing sections (tables, logs) last in each file so appends land in the right place.
- Write only what nobody else wrote: reference background, findings, and review comments by path and section.
- Never put a filled-in `RESULT` line in any prompt or record file; describe it in words or keep `<...>` placeholders so the monitor cannot match an example.
- One commit per development task; if a worker discovers a trap for later workers, add it to the shared constraints in `brief.md` before the next dispatch.

**Before creating the record, writing a task file, handling a worker handover, or dispatching a task that keeps a live service running, read [`references/record-format.md`](references/record-format.md)** for the required sections of each file, minimum shared constraints, deliverable/RESULT format, and managed-service rules.

## 5. Dispatch

For each task that can start:

1. Make sure that it is not running: check `status.md` and `herdr agent list`.
2. Make the task branch with `git switch -c <branch>`, so the shared checkout is on it, and record the base revision in the task file. Workers do not switch branches. For parallel code tasks, do the worktree setup in [`references/parallel.md`](references/parallel.md) instead.
3. Start the worker with `bash <skill folder>/dispatch.sh <agent name> <kind> "<prompt>" -- <start arguments>`. Take the kind, model, and start arguments (including the permission flag) from the task table (step 3). The script opens a tab in the current folder without focus, starts the agent, waits until it is ready, sends the prompt, reads the screen before and after the prompt, and waits until the agent shows `working`. Herdr can report a dialog as `idle` (the folder trust dialog, the Codex hook review), and such a dialog eats the prompt.
   - **Exit 0**: the agent works on the prompt. The script prints the pane id.
   - **Exit 2**: a dialog waits. The script prints the screen. Show the dialog to the user and ask before you answer it (`herdr pane send-keys <pane id> <key>`). Then run `bash <skill folder>/dispatch.sh --resend <agent name> "<prompt>"`. It waits until the agent is ready, sends the prompt, and returns 0 only when the agent shows `working`. The answer of `herdr agent prompt` can show an old state (`done`), so do not use it to check. If the message says that the prompt was sent before the dialog, and the screen shows that the agent took it, only answer the dialog. `--resend` sends nothing to an agent that already shows `working`.
   - **Exit 1**: a Herdr error, or the agent did not start to work on the prompt. Read the message and the screen, and do not start a second agent with the same name.
4. Keep the prompt to a few sentences: which task, which sections of `brief.md` and `tasks/<agent name>.md` to read, continue until the done criteria are met without waiting for confirmation, and reply as the deliverable says at the end. Give the round number in words (for example "this is round 1"), and keep the round of each task in `status.md`. Do not put a filled-in RESULT line in the prompt. Add changes since you wrote the record (for example "Task D is done in <commit>, and all tests pass again"). Do not add `--wait`.
5. After the prompt is sent, start the monitor (step 6) and update `status.md`.
6. About one minute later (scheduled per [`references/agents.md`](references/agents.md)), read the screen once (`herdr agent read <name> --source recent-unwrapped --lines 15`). A worker that cannot use its model stops at once with an error, for example HTTP 403, `Not logged in`, `No API key found`, or `model is not supported`. Herdr then shows it as `done` or `idle`, and the monitor ends only after 10 minutes (exit 5). On such an error, stop the monitor. For a reviewer, go to the next kind in [`references/review.md`](references/review.md). For other roles, ask the user. A Claude account without credits for one model shows `out of usage credits`.

Name each agent `<work>-<task>` (for example `refactor-p3-http`), so that `herdr agent list` keeps it apart from agents of other projects. A coordinator that you start, for example at a context handoff, gets the tab label `[coord] <goal>` and the agent name `coord-<goal>` (for example `coord-refactor-p3`), so that the user finds it at once. `<goal>` is the short goal of the new session, as in step 3 of `handoff.md`. Herdr agent names allow only lowercase letters, digits, `-`, and `_`.

## 6. Wait

Do not wait for results with `herdr agent wait` or `agent prompt --wait`. They return at the first pause, and in a long task the agent is often idle for a short time between steps. Give each running agent one monitor, and run it in the background:

```bash
bash <skill folder>/wait-settled.sh <agent name> <round> 480
```

Run the command as it is shown, with nothing after it (no `; echo`). Then the exit code of the monitor is the exit code of the background command, and the completion notice shows it without one more read.

The monitor checks the agent state and the screen every 45 seconds. It ends when the screen shows the RESULT line of that round with a value after `commit=` and after `summary=` (exit 0, and it prints the line). `idle` alone is not the end. The other exit codes:

- **2**: the agent is `blocked`, or it is `idle` or `done`, no RESULT line of this round is on the screen, and a known dialog is on the visible screen. The agent waits for a person.
- **3**: the agent is gone.
- **4**: the timeout in minutes (third argument, default 480) ended. A timeout is not a failure of the task: read the agent state before you send anything again. Do not send the prompt again.
- **5**: idle, no result. The agent was `idle` or `done` for 10 minutes without the RESULT line, and the visible screen did not show `still running` for a shell, a monitor, or a background agent. A check that cannot read the pane starts the 10 minutes again, and it does not end the monitor with exit 0 or 5, or with exit 2 for a dialog. Read the screen before you type anything.

If the task continues after exit 2, 4, or 5, start a new monitor with the same round.

- **Get the result the way your host does it.** Follow your host section in [`references/agents.md`](references/agents.md). If you do this wrong, coordination stops and nothing tells you.
- **One monitor for each agent.** Before you start one, and especially after a wait was interrupted or cut, or after a session resumed, run `pgrep -fl "wait-settled.sh <agent name>"`. If the old one runs and you can get its result, keep it. If it runs and you cannot get its result, kill it and start a new one. Two monitors send two signals for one event, and if you act on both, you dispatch the work two times.
- **Blocked.** Read the screen with `herdr agent read <name> --source recent-unwrapped --lines 30`. If that is empty (Codex dialogs can be), use `herdr pane read <pane id> --lines 30`. Show the dialog to the user and ask before you answer. For Claude Code and Codex, Herdr reads the state from the screen. A new kind of dialog can show as `idle`. If a summary is missing after `idle`, read the screen before you type into the tab.

## 7. Review

When the monitor exits 0, read only the coordinator summary first. Do not read the terminal or the full summary:

```bash
awk '/^## Coordinator summary \(<agent name>\)/{f=1; print; next} f && /^## /{exit} f' <summary path>
```

If the summary starts with `BLOCKED`, do not review: remove the block, write the decision in the decision table, and send the original agent the next round.

A task with code changes gets a two-part review from the base revision in the task file (local review skill or repo language reviewer, plus a cross-vendor bug reviewer tab on diffs of 40 changed lines or more). Do only light checks yourself; send test runs and rework to a worker.

**Before reviewing a task, choosing a fallback bug reviewer, checking live services, sending rework, or accepting, read [`references/review.md`](references/review.md)** for the size thresholds, review skills, `git diff` export, nearest `AGENTS.md` rule, cross-vendor fallback chain (the sole exception to switching kind without asking), two-round stop rule, 20-minute time box, evidence checklist, 35% worker context check, and acceptance steps.

After acceptance, check your own context as in step 8.

## 8. Recover and hand over

**After a compaction, after a resumed session, after taking over, when state is uncertain, or when your own context exceeds 35% after an acceptance, read [`references/handover.md`](references/handover.md)** before dispatching or reporting.

- Never dispatch a task shown as running in `status.md` again until `herdr agent get` confirms its agent is gone.
- When the user asks for progress, report what you just checked from `status.md`, Herdr, and Git, not what you remember.
- Check your own context after each acceptance (if your environment shows it); hand over as soon as it exceeds 35%.

## 9. Finish

- Tick the plan as the project rules say. Update the issue list and the to-do list of the project.
- Report each task: what it did (commits, summary), what the agent decided, what is not verified or is postponed, and what the user must decide.
- List the tabs that you opened, and ask the user whether to close them (the user can want to read the records first). Make sure that each agent stopped the services, simulators, and browser sessions that it started.
- Commit the files that you own in one commit, as the repository rules allow. Coordinator mode does not authorize commits, pushes, or releases. The record, with the summaries of the workers, stays in `tmp/<date>-<work>/`.
- At the end of the report, ask the user whether to run a retrospective. The agent cannot start this skill, so the user types `/mattpocock-skills:retro`.
