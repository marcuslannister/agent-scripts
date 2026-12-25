# Review, rework, and acceptance

Use this reference during [step 7](../SKILL.md#7-review) when a worker finishes, when you dispatch or read a review, when a bug reviewer fails to start, when you send rework, or when you accept a task.

## Reading the result

When the monitor exits 0, read only the coordinator summary first (using the `awk` command in step 7). Do not read the terminal or the full summary.

- Read the terminal only when the monitor reports blocked, timeout, agent gone, or idle with no result (exit 5), or when there is no summary, and limit the lines (`herdr agent read <name> --source recent-unwrapped --lines 30`).
- In the full summary, read only the section that you need: when the summary and the evidence do not agree, or when you need the details of an unverified item or of an item for the coordinator.
- For details that the next task needs, give that task the path and section, and let it read them.

If the summary starts with `BLOCKED`, do not review. Remove the block: decide the question, widen the file list if no running task owns those files, or dispatch the missing work first. Write the decision in the decision table, then send the original agent the next round, as for rework below.

## Two-part code review

A task with code changes gets a review in two parts. Both use the base revision from the task file. Give each reviewer:

- The verified facts about the environment (probe output, API shapes, tool versions), not only the diff, so it does not report guesses as findings.
- The nearest `AGENTS.md` of each changed folder as the coding standard. Reason: a folder rule (for example a cost rule for hooks) applies to the diff also when the task file does not name it.

### Part 1: Second review, chosen by size

- If the repository defines a reviewer agent for the language of the diff (for example `elisp-reviewer` in `.claude/agents/`), run it, because it knows the repository rules that a generic review misses.
- Otherwise, if the diff has fewer than about 200 changed lines in one module, run the `ponytail:ponytail-review` skill on it.
- Otherwise, run the `mattpocock-skills:code-review` skill. Use the base revision as the fixed point and the task file as the spec.

### Part 2: Bugs, regressions, and security (40 changed lines or more)

- **40 changed lines or more**: dispatch the review in a new tab as a read-only task (step 5), with the kind and start arguments of the bug reviewer (step 3).
  - First write the diff to the record from the repository root: `git diff <base>...HEAD -- . > <record>/evidence/<agent name>.diff`, and give the reviewer that path.
  - The task file also names the review skill by the size rule of Part 1: `ponytail-review` under about 200 changed lines in one module, otherwise `code-review` with the task file as the spec. This applies to each reviewer kind (Codex, Pi, agy). Write the skill name as that CLI shows it.
  - `code-review` is installed as manual-only, so the reviewer does not see it in its skill list: tell it to read `~/.agents/skills/code-review/SKILL.md` and follow it. If the reviewer does not have the skill, it says so in its report and reviews without it.
  - Its report goes to a fixed path and starts with a summary: the conclusion, then one line for each finding (number, severity, location).
- **Below 40 changed lines**: read the full diff yourself instead, and write this in the decision table.

Accept or reject each finding with evidence. If you are still not sure of the result, dispatch the `review` role (see [`references/agent-selection.md`](agent-selection.md)).

## Cross-vendor bug reviewer fallback

The bug reviewer comes from another vendor than the workers when possible. Reason: a second vendor finds other faults than the vendor that wrote the code.

If the reviewer cannot start, or stops at once with an access, authorization, or usage-limit error (for example HTTP 403), do not try the same kind again. Use the next one in this order, skip the ones already tried, and write each change in the decision table:

1. **Codex**: `--kind codex`, `-m gpt-6.3-astra -c model_reasoning_effort=medium`.
2. **Pi** with the nearest model that it offers (`pi --list-models astra`): `--kind pi`, `--model openai-codex/gpt-6.2-astra --thinking medium`.
3. **Account default**: `--kind claude` with no `--model` and no `--effort`.

When the reviewer and the workers use the same vendor, for any reason (a fallback, or the user chose it), the report to the user says "same-vendor review" and gives the reason, for example "Codex was blocked (HTTP 403)" or "chosen by the user".

This is the one case where you change the kind without asking the user.

## Stop rule and time box

- **Stop rule**: after two review rounds on one task (a round is one review and one rework), only a regression blocks. A regression is a case that the base or an accepted commit handled correctly, and the change now breaks. Do not send other findings to rework. Make each one a follow-up issue, and write the decision in the decision table. Reason: in a review of a hand-written parser, each round finds a new corner case, so the loop has no end.
- **Time box**: a review task asks at most two focus questions. The reviewer can test each one on this machine. The task gives the verified results (test counts, probes), so the reviewer does not run them again. The time box is 20 minutes. When it ends, the reviewer finishes a check that may show a High finding, then reports. The report has a "Not checked" section. Read it. For a risky item (security, data loss, a guard that may fail open), send a second review on that item only. Reason: careful work goes to the risky part, and the rest of the review stays short.

## Coordinator checklist

Before accepting, check:

- The done criteria are met, with evidence: test output and counts, screenshots, measurements, not only "tests pass".
- The worker stayed in scope. Record its own decisions and report them to the user.
- You handled each item in "For the coordinator": text for the shared files, objections to your decisions, and problems that it found.
- When the worker closes an issue or gives a root cause, the claim and the evidence agree. If not, ask.

### Live service confirmation

If the task left a service for the user, after the check give the user the URL and how to look at it. Set the state to `waiting for the user`, and do not accept yet. After the user confirms, tell the original agent with `herdr agent prompt` to stop the service and report. Then accept. Do not kill the pid yourself: this session does not execute, and only the original agent knows the background job or pane of the service.

## Rework and context limits

Do only light checks yourself (the summary, the review, the diff stat, the commit). If a check needs a run of the tests or the application, send it back to the agent or dispatch a verification task.

- Send rework to the original agent first, because it knows the code.
- Before each rework or follow-up prompt to an existing agent, read its context use from its status line:

  ```bash
  herdr agent read <name> --source recent-unwrapped --lines 6
  ```

- If context use is more than 35%, or its summary has a `Handover` section, do not send the work to that agent. Get the handover as in [`references/record-format.md`](record-format.md) if it is missing, then start a new agent (same kind, unless the user says otherwise) whose task file points to the handover. Reason: each step with a large context is slow, and a worker can decline its own handoff hook.
- Otherwise, use `herdr agent prompt` with the path of the review findings. Give the next round number in words (as in step 5). Write that round in `status.md`, then start a new monitor with it (step 6). Reason: the RESULT line of the old round is still on the screen.
- After the rework, review the changed part again. Reason: a review of the full diff reads again what the last review already checked.
  - Export the rework-only delta from the repository root: `git diff <reviewed commit>..HEAD -- . > <record>/evidence/<agent name>-delta.diff`. `<reviewed commit>` is the commit that the last review read, not the review baseline, which moves only at acceptance.
  - Give the reviewer the delta as the scope, and a new full base diff as context only. Use the delta size for the size rules of Part 1 and Part 2.
  - If the work is not committed, copy the changed files to `<record>/evidence/` before the rework, and make the delta against that copy.

## Acceptance

After you accept:

1. Set the state to `accepted` in `status.md`.
2. Move the review baseline to the commit that you reviewed.
3. Update the shared files that you own.
4. Tell the agents that depend on this change what changed and what to read again.
5. Check your own context as in [`references/handover.md`](handover.md).
