# Recover and hand over

Use this reference during [step 8](../SKILL.md#8-recover-and-hand-over) after a compaction, after a resumed session, after you take over, when you are not sure of the state, or when your own context exceeds 35% after an acceptance.

## Recover state from sources

Before you dispatch or report, rebuild the state from disk and Herdr:

1. Read `status.md`, and `handover.md` if it exists.
2. Run `herdr agent list`. For each task that is not accepted, run `herdr agent get <name>`: does it exist, and what is its state?
3. Run `pgrep -fl wait-settled.sh`, and compare the monitors with the record.
4. Run `git log --oneline <review baseline>..HEAD`, `git status --short`, and `git worktree list`: what landed while you were away, and which parallel tasks are not merged?
5. Correct the record, start only the missing monitors, and continue.

If the record shows a task as running, do not dispatch it again until you know that its agent is gone. When the user asks for progress, report what you just checked, not what you remember.

## Hand over when context exceeds 35%

Context only grows. A record on disk does not remove old history from it. Thus, long work needs a new session. After each acceptance, check how much of your context is in use (in the way that your environment shows it; if you cannot see it, skip this). If it is more than 35%, hand over at this acceptance point. Do not wait until it is higher:

1. Update `status.md`. Write `handover.md`, 20 lines at most: what you wait for, the next step, and the judgments and spoken user decisions that are not yet in the record.
2. Kill the monitors that this session started (`pkill -f "wait-settled.sh <agent name>"`; in Antigravity (`agy`), also cancel any active monitors or timers with `manage_task`). If they stay, they wake this session when they end, and two coordinators act.
3. Open a new tab in the current workspace, and start an agent of your own kind, with your own model and effort (no `--model` if you run on the account default). Give the tab the label `[coord] <goal>` and the agent the name `coord-<goal>`, as in step 5. The prompt invokes this skill explicitly (`/herdr-coordinator` in Claude Code or Antigravity (`agy`), `$herdr-coordinator` in Codex), followed by: "Take over the coordination in tmp/<date>-<work>/: recover as in step 8, then continue." (If tracking in Kanzo, also name the Kanzo task ID.)
4. Tell the user which tab took over. This session then stops: it does not dispatch, and it does not reply to agents.

If the user wants a `/compact` in place, do it. After the compaction, also start with the recovery steps above.
