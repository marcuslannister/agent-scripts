# Kanzo tracking

Use this reference when the user names a Kanzo task (like `home#12`) or asks you to track the work in Kanzo. Kanzo is the only issue board. Do not use `tsk`.

Kanzo holds what to do: the issue, its state, and short progress notes for the user. The coordination record holds how this run does it. `status.md` stays the source of truth, and Kanzo only mirrors it.

## Rules

- **Only you write to Kanzo.** Workers do not, and their task files do not mention it. One writer keeps the board correct and keeps the context of the workers small.
- **At the start:** read the task with `get_task`, including its comments, as the input for step 1. Set `status: doing`. Write the task ID at the top of `status.md`.
- **After each acceptance:** add one comment with `add_comment`: the task, the commit, and the summary path. Keep it to one or two lines. Do not copy the summary.
- **Findings outside the scope:** for each item in "For the coordinator" that does not belong to this issue, create a follow-up task with `create_task` in the same project. Give it a short description and the path of the evidence. Tell the user the new IDs.
- **When you finish or are stuck:** set `status: review` with `update_task`, and add a comment: what is done, what is open, and how to resume (the record folder and the coordinator tab). If you opened a pull request, set `url`.
- **Handover (step 8):** the prompt to the new coordinator names the task ID. The new coordinator writes to the same task.
- **Do not** set `done`, and do not change a task with `human: true`. The user does those.
- Kanzo runs over HTTP and cannot see your folder. Pass `project` when you create a task. `list_projects` gives the slugs.
