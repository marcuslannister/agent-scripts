# Web research

Use these tools when Kagi (`kagi_search_fetch`, `kagi_extract`) or Anvil (`http-fetch`) MCP servers are exposed in the current runtime; otherwise use the runtime's built-in web search and fetch tools.

- Search with `kagi_search_fetch` and keep `extract_count` at 0, then read the pages you need one at a time. Inline page text can exceed the result limit.
- Read a page with `http-fetch` (under `mcp__anvil-emacs-eval__`) and `selector="p"`. A `selector` that matches nothing returns the whole page body, so check `extract-miss` in the result.
- For a page in Chinese or another non-ASCII language, start with `kagi_extract`: it returns clean markdown in one call, and `http-fetch` returns such text as octal-escaped bytes.
- For a page that needs JavaScript or gives an empty result, use `kagi_extract` or `browser-fetch`.
- Screenshot or live-UI bugs: use `$browser-use`.
- X/Twitter post: read `https://api.fxtwitter.com/<handle>/status/<id>` (JSON, no auth). Nitter is dead.
