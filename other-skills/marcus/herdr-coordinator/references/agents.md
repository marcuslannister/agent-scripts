# Host agent runtimes

Read only the section for the CLI that runs this coordinator session. Use it in [Before you start](../SKILL.md#before-you-start), [step 5](../SKILL.md#5-dispatch), and [step 6](../SKILL.md#6-wait).

## Claude Code

A background command wakes you when it ends. Start the monitor with `run_in_background` of Bash, and come back on its completion notice. While a monitor runs, you can end your turn. Say in one or two sentences what runs and what you wait for.

## Codex

A background command does not wake you when it ends. When the tool call returns, the command still runs, and you get only a session id. To get later output, poll with that id (`write_stdin` with empty input).

- Write the session id of each monitor in `status.md`. After a compaction, it is the only place to find it.
- During coordination, do not end your turn. Poll in the turn. When more than one agent runs, poll their sessions in turn.
- After a wait is interrupted (the user pushes Esc, or a poll is cut), the monitor process usually still runs. Find it with `pgrep`, and continue to poll with the session id from the record. Do not start a second one.
- When you need a decision from the user, ask, and continue to poll the other agents. The reply of the user arrives during the turn.

## Antigravity (agy)

A background command wakes you when it ends. Do not poll in a loop or use shell `sleep` as a timer.

- **Start each monitor in the background**: run `wait-settled.sh` with `run_command` and `WaitMsBeforeAsync: 500`. It returns a background task immediately; the system delivers its exit code and output automatically when it finishes. While monitors run, end your turn after stating in one or two sentences what runs and what you wait for.
- **Schedule the 1-minute screen check (step 5 item 6)**: call `schedule` with `DurationSeconds: 60`, `TimerCondition: "any"`, and a `Prompt` naming the worker to inspect (`herdr agent read <name> --source recent-unwrapped --lines 15`). `TimerCondition: "any"` cancels the timer early if a monitor notification arrives first.
- **Inspect and cancel tasks**: use `manage_task` with `Action: "list"` to see active monitors and schedules, `Action: "status"` to check recent output, and `Action: "kill"` to stop a monitor or timer (for example when the 1-minute check finds a startup failure, or before handing over in step 8). When recovering after a takeover, also check `pgrep -fl "wait-settled.sh <agent name>"`, because `manage_task` lists only tasks started by this session.
- **Slow `dispatch.sh` starts**: `run_command` waits at most 10 seconds (`WaitMsBeforeAsync: 10000`) before backgrounding. If `dispatch.sh` crosses 10 seconds (for example while Codex starts), let it finish in the background and wait for its completion notice; do not run `dispatch.sh` a second time.
