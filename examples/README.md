# Examples

## `smoke/`: check that an executor works on your machine

A read-only brief that asks the executor to list the files in a folder. The last line is in Chinese
on purpose: it checks that non-ASCII text survives the trip through stdin.

```bash
mkdir -p /tmp/awr-smoke && cd /tmp/awr-smoke && echo hello > a.txt
python <skills>/dispatch/scripts/run_claude.py --task <repo>/examples/smoke/list-files_brief.md \
    --mode read --workdir /tmp/awr-smoke --model <your cheapest model>
```

Swap `run_claude.py` for `run_codex.py` or `run_gemini.py`. The reply lands in
`examples/smoke/list-files_brief_last.md` (ignored by git), and the last lines printed look like:

```
claude exit=0 minutes=0.1 mode=read workdir=/tmp/awr-smoke
session=2c86...
last=.../list-files_brief_last.md
```

Run trial sessions in an isolated config folder if you do not want them in your history; see
"Keeping trial runs out of the real environment" in each executor's reference.

## `todo-app/`: what the documents look like for a small war room

A fictional feature ("shared lists" in a to-do app), showing:

- [`core.md`](todo-app/core.md): the core document and usage paths written at the start;
- [`board.md`](todo-app/board.md): a few cross-block board entries;
- [`sync_brief.md`](todo-app/sync_brief.md): one leader's build brief for an executor.

They are short on purpose. Real ones are as long as the work needs.
