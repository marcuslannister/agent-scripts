# Coordination record format

Use this reference during [step 4](../SKILL.md#4-coordination-record) when you create the coordination record, write a task file, handle a worker handover, or dispatch a task that keeps a live service running.

## Record folder

Before the first dispatch, make the coordination record in a folder of the project that Git ignores, for example `tmp/<date>-<work>/`, with the start date. If the project does not ignore it, add the folder to `.git/info/exclude`, not to `.gitignore`.

- Write in the user's language, and give the reason for each rule.
- All records, including rework tasks, go here and are not committed: they record the coordination only, and in Git each status update makes one more commit.
- Scripts, generated files, and evidence from research and verification also go here, from you and from the workers. Screenshots go in `screenshots/`.
- Use only this one folder for all the work, and write its path in each task file. If a worker chooses a place, it makes a second folder, and the user must look in two places.

Keep stable content apart from content that changes, and write only the change each time. In each file, put the part that grows (a table or log that gets new lines) as the last section. Then a new line that is appended to the file lands in the correct section.

## The four record files

### `brief.md`

Shared by all workers. It seldom changes after you write it. At the top, say that the coordinator wrote this file, and that a worker can object to a coordinator decision in its summary. Keep the sections in this order:

1. **Required reading**: what all workers read first, and what each task reads, to the file and section.
2. **Task table**: task, agent name, role, agent kind, dependencies, how to verify, task file.
3. **Shared constraints**, at minimum:
   - Do only your own task. Do not start the next one. Do not edit the coordination record.
   - Work on the task branch that the task file names. The coordinator made it and checked it out. Do not switch branches: all agents share one checkout, so a switch moves everyone. Commit there, so the review has a base revision.
   - Change only the files and modules that your task file lists. If you cannot finish without a change outside that list, or something that you need is missing, you are blocked: stop, start the coordinator summary with `BLOCKED: <what you need, and from whom>`, and end with the RESULT line of this round. Reason: without a RESULT line, the coordinator learns of the block only after 10 idle minutes.
   - `git add` only your own files. Do not stash, check out, or reset uncommitted changes of other people.
   - Whether the worker can open helper tabs (if yes, which kind, and the worker stays responsible for them).
   - Which shared files the coordinator owns (for example the issue list, the to-do list, the root `AGENTS.md`, the progress checkboxes of the plan). Findings outside the scope go to "For the coordinator" in the summary.
   - If a permission or trust dialog opens, stop and wait. Do not answer it with a guess.
   - If a context or handoff hook tells you to hand over, do not ignore it, and do not open a new tab yourself. Stop at a safe point, write a `## Handover (round <n>)` section at the top of your summary (what changed, what is committed, what is done and not done, the next step, the problems), and end with the RESULT line of this round. Reason: a worker that continues with a full context is slow, and a tab that it opens has a different agent name, so the monitor does not see its result.
   - If the project keeps a changelog, each rework commit also updates the worker's changelog entry when the rework changes a number or a behavior that the entry states. Reason: an old entry costs one more round to fix.
4. **Deliverable**:
   - A summary at a fixed path in the record folder. Its first section is `## Coordinator summary (<agent name>)`, 15 lines at most. Its first line is `DONE` or `BLOCKED: <reason>`. Then: the result, the commits, where the evidence is (test output and counts, screenshots, measurements), the worker's own decisions, what is not verified, and what is for the coordinator.
   - Commit the code only. The summary stays in the record folder and is not committed. Do not commit only for progress. A task without code changes (research, verification) does not commit.
   - The last reply in the tab ends with exactly one RESULT line, alone on its line, in plain text (not in a code block): `RESULT <agent name> round=<n> commit=<hash|none> summary=<path>`. The first dispatch is round 1, and each rework is the next round. The prompt gives the round number.
   - The monitor (step 6) waits for this line, so a prompt or a record file never contains a filled-in RESULT line: describe the line in words, or keep the `<...>` placeholders. Reason: the worker's screen shows what it is told and what it reads, and the monitor can take a filled-in example for the result.
5. **Decision table**, the last section: number, question, decision, who decided. Add each new decision as a new row at the end of the file.

### `tasks/<agent name>.md`

One file for each dispatch. Rework, handover, and experiments each get a new file. Write a new file; do not append to `brief.md`.

Include:

- The base revision and the task branch.
- The scope.
- The files and modules that the worker can change.
- The near files and modules that it must not change (for example a public interface, test baselines, the files of a parallel task).
- The done criteria and the checks to run.
- What to read this time.

Write only what nobody else wrote. For background, findings, and review comments, give the path and section (for example "Fix items 1 and 3 in review.md. Do not change item 2, see decision 17"). Do not repeat the text: you write it once and the worker reads it once, and both use context for nothing.

For a worker handover, first tell the old agent to write a `Handover` section in its own summary (how far it got, the next step, the problems it found). The new task file points to it and adds only your decisions. Write the handover yourself only if the old agent is gone.

### `status.md`

Only you edit it. Track:

- For each task: the state (`planned`, `in progress`, `to review`, `rework`, `waiting for the user`, `accepted`), the agent name and tab, the result commit, and the wait handle when necessary.
- The review baseline (the last commit that you reviewed).
- The log as the last section, with one line for each event: append each new line at the end of the file.

To change a state, replace only that line. Do not put the full old and new text in a command with a script.

### `handover.md`

Create this only when you hand over coordinator duties (step 8). It is a separate file, so the log stays the last section of `status.md`.

## Tasks that keep a live service running

If a task starts a service for the user to look at (a preview page, a local site) and keeps it until the user confirms, then starting, keeping, and stopping the service are all in the scope of that task. Do not give them to another task: the next agent cannot manage a process that it did not start. Write this in the task file:

- Run it as a managed process. Claude Code uses `run_in_background` of Bash. Codex and other agents without background jobs open a second Herdr pane in their own tab and run it in the foreground. After delivery, the agent stays in its tab and keeps the service.
- Do not use `nohup`, `setsid`, `disown`, or `start_new_session=True`. Such a process leaves management, the user cannot see it, and the only way to stop it is to kill a pid.
- Put the URL, the background job or pane, and how to stop it in the summary and in the last reply.

## Commits, traps, and external edits

- **Memory outside context**: Compaction, a resumed session, a usage limit, and a new session all lose what is only in your head, and an old memory makes you dispatch again or report an old state. Update `status.md` first, then act.
- **Commit cadence**: One commit delivers the change of one development task. Do not commit only for progress. Keep the shared files that you own in the working tree, not added, and commit them all once at the end. For long work, you can commit them after you accept a group of related tasks.
- **New traps**: If a worker finds a trap for later workers (a hook that reorders a whole file, a command that loses uncommitted changes), add it to the shared constraints in `brief.md` before the next dispatch.
- **External record changes**: If the record has a change that you did not make, a change from the user is a new rule, and a change from a worker is out of scope.
