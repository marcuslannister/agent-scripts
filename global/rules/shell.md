# Shell limits and hook details

## zsh

- Never name a variable `status`.
- Use an array for a loop over multiple items. A scalar string does not split into words as in bash.
- Store a command in a function, not a variable: `g() { env -u GITHUB_TOKEN gh "$@"; }`. A variable such as `G="env -u X gh"` does not split into words, so `$G args` fails with `command not found`. Give the function a name that is not an alias in the user's profile: `G() { … }` fails with `defining function based on alias`. Check with `type <name>` first.
- `$EPOCHSECONDS` is empty until `zmodload zsh/datetime`. Use `date +%s` instead.
- Quote every URL or path that contains `?`, such as `gh api 'repos/o/r/contents/f?ref=main'`.

## Tools

- A multi-line `sd -F` can match nothing and still exit 0. Use `mcp__anvil-emacs-eval__file-replace-string` or `Edit` for multi-line text.
- For a `sd` pattern that starts with `-`, put `--` before the pattern: `sd -F -- '-L lisp' '-L user-lisp' file`.
- macOS `/usr/bin/curl` (SecureTransport) has no `--tlsv1.3` and exits 4, so a loop over it reports every host as failed. Test TLS 1.3 with `openssl s_client -tls1_3`, or Python `ssl`. Count the failure types before you trust a result of zero passes.
- `stat` is GNU coreutils here: use `stat -c %y file` for the modification time. `stat -f` prints file system status, not file data.

## ssh

- If a remote host lacks `rg`, `fd`, `sd`, or `eza`, use `grep`, `find`, `sed`, and `ls` there.
- For multi-step remote scripts, write the script to a local scratch file and run `ssh host sh -s < file` instead of quoting nested shell escapes inline.

## Anvil org module

Anvil's `org` module is off: `my/anvil-modules` in `~/.emacs.d/user-lisp/init-local-anvil.el` leaves it out. It conflicted with interactive Emacs buffers and caused many Syncthing conflict files.
