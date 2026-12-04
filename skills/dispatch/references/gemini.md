# Executor: Gemini CLI

What is specific to the official Gemini CLI. The general flow is in [../SKILL.md](../SKILL.md).

> Status: the launcher's command line is covered by tests, but a full run has not yet been verified
> against a live Gemini CLI session (the account used for release checks was not eligible). Treat the
> first run on your machine as a smoke test: check `<brief>_gemini.err.log` and that `_last.md`
> holds the reply.

## Install and sign in

Install the Gemini CLI and sign in yourself, using one of the authentication methods its own
documentation lists (Google account, API key or Vertex AI). Which methods are available depends on
your account; the launcher simply uses whatever the CLI is configured with. If the run fails at
sign-in, the reason is in `<brief>_gemini.err.log`.

## Good at

Looking at images: reviewing screenshots for layout, visual hierarchy and taste; reading diagrams;
blind tests ("what does this screen let you do?"). Also small, well-bounded edits and second-opinion
reviews. Large content and long construction work usually belong to another executor.

Use a **fresh session for each one-off review**, so earlier screenshots do not colour the verdict.
Use **one resumed session** for multi-round tweaks of the same thing.

## Command

```bash
python <skill-dir>/scripts/run_gemini.py --task <brief.md> [--mode read|write|full] \
    [--workdir <dir>] [--model <model>] [--resume <session>] [--add-dir <dir>] [--trust] \
    [--require-closed <program>] [-- <extra gemini args>]
```

It runs `gemini -p "<short pointer>" --output-format json ...` with the brief on stdin. The reply's
`response` field becomes `<brief>_last.md`.

`--mode` defaults to `full`. `--workdir` defaults to the caller's current directory.

| Launcher option | Gemini CLI setting |
|---|---|
| `--mode read / write / full` | `--approval-mode plan / auto_edit / yolo` |
| `--add-dir` | `--include-directories` |
| `--trust` | `--skip-trust` (trust the work directory for this run) |

To have it look at screenshots, list their paths in the brief and give it read access to their
folder (`--workdir` or `--add-dir`); ask for one verdict per image.

## Sessions

The launcher starts every new run with its own session id (`--session-id`) and prints it as
`session=<id>`; pass it to `--resume` for the next round. Run rounds of one session one after another.

## Keeping trial runs out of the real environment

The CLI keeps history and settings under `~/.gemini`. For a trial run, point the home directory at a
temporary folder holding a copy of only the credential files it needs, then delete the folder.
