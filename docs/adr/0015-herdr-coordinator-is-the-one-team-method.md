---
status: accepted
---

# `herdr-coordinator` is the one team method

The `architect` skill (Method A) is removed, with the `Explore`, `implementer`, and `reviewer` subagents that it drove (`claude-code-settings/agents/`). `herdr-coordinator` (Method B) stays as the one team method. It is not divided into three skills (explore, implement, review), because each one would need a copy of the dispatch, wait, review, and Kanzo steps.

Reasons:

- Two methods did the same job, and their review rules had to be kept the same by hand.
- The subagents pinned a model (`opus`, `sonnet`, `haiku`). On an account that cannot call Anthropic models, each call failed at once with HTTP 403.

## Consequences

- The coordinator does small lookups itself (paths and line numbers, about 3 at most). A larger exploration is a Herdr research task. Claude Code's built-in `Explore` is used again, but the coordinator does not depend on it.
- `herdr-coordinator` pins no model for the coordinator (it recommends Sonnet with the default effort). It matches each worker task to a role of its role table (plan, design, advisor, develop, ui-develop, core-develop, review, verify, chore, Worker, or bug reviewer), and does not ask which models to use. A model that the user gives replaces the table value; if the model is not in the list of its kind, the coordinator asks the user to check it. (Before 2026-12-21, it used tiers and asked once in a session whether they used the Claude models or the account default. Before 2026-12-12, it asked once for each role.)
- The bug review comes from another vendor than the workers when possible: Codex, then Pi with an OpenAI model. If neither works, the review uses the account default, and the report says "same-vendor review".
- Skills can still start built-in subagents (for example `mattpocock-skills:code-review`).
- The global rule that asked for a model for each subagent type is removed from `tooling.md`, to keep the always-loaded context small. Outside the coordinator, subagents use the session model.
