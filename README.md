<p align="center">
  <img src="assets/logo.svg" width="104" alt="agent-war-room logo: a round table with a lead seat linked to three seats">
</p>

<h1 align="center">agent-war-room</h1>

<p align="center">
  <b>Run big software work with a team of AI agents. You show up at the start and at the end.</b><br>
  In between, a reviewer and a watchdog hold the line, and an executor's "done" counts only after someone else re-runs it.<br>
  <sub>Two agent skills for Claude Code and Codex: <code>war-room</code> runs the team; <code>dispatch</code> hands work to Codex, Gemini CLI or Claude Code and checks it.</sub>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#executors">Executors</a> ·
  <a href="#case-study">Case&nbsp;study</a> ·
  <a href="#repository-layout">Layout</a> ·
  <a href="README.zh-CN.md">中文</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
    <img src="docs/images/flow-light.svg" width="900" alt="How the war room works: you talk to the lead at the start and at the end; the lead starts leaders; leaders brief executors and re-run their results; a reviewer checks every block; a watchdog wakes the lead when nothing moves.">
  </picture>
</p>

---

**What is different here**

- **You appear twice.** At the start you agree on what to build; at the end you approve a report.
  In between, the agents ask you only in five cases: they cannot agree, something is irreversible,
  it costs money, it faces the outside world, or it would reverse a direction you set.
- **Gates in the middle.** An independent reviewer checks every block for real problems, with a
  round limit. A watchdog wakes the lead when nobody is working. A separate test line writes
  end-to-end tests from your usage paths without reading the implementation.
- **"Done" is not evidence.** An executor's report is a claim. Leaders re-run the tests, read the
  diff and look at the screenshots before anything counts.

It is not a framework. There is no server and no orchestration code to run: the skills are written
procedures your existing coding agent follows, plus small launcher scripts for the executor CLIs.

## Install

Install **both** folders from `skills/`: `war-room` relies on `dispatch` for everything about handing
work to an executor. Pick one scope per client.

| Client | Project scope | Personal scope | Invoke |
|---|---|---|---|
| Claude Code | `.claude/skills/<skill>` | `~/.claude/skills/<skill>` | `/war-room`, `/dispatch`, or just describe the task |
| Codex | `.agents/skills/<skill>` | `~/.agents/skills/<skill>` | `$war-room`, `$dispatch`, the skill picker, or just describe the task |

```bash
git clone https://github.com/akitokunnn/agent-war-room.git ~/agent-war-room

# Claude Code, personal scope
mkdir -p ~/.claude/skills
cp -r ~/agent-war-room/skills/war-room ~/agent-war-room/skills/dispatch ~/.claude/skills/

# Codex, personal scope
mkdir -p ~/.agents/skills
cp -r ~/agent-war-room/skills/war-room ~/agent-war-room/skills/dispatch ~/.agents/skills/
```

Prefer symlinks (`ln -s`) if you want `git pull` in the clone to update the installed skills. On
Windows, copy the two folders with Explorer or `Copy-Item -Recurse`. Removing the folders uninstalls
them. See [Claude Code skills](https://code.claude.com/docs/en/skills) and
[Codex skills](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) for where each client looks.

### Requirements

| Component | Needed for |
|---|---|
| Python 3.9+ | The executor launchers (standard library only) |
| Git | Worktrees, diffs, the acceptance checks |
| Bash | The watchdog (Git Bash works on Windows) |
| At least one executor CLI, signed in: [Codex](https://github.com/openai/codex), [Gemini CLI](https://github.com/google-gemini/gemini-cli), [Claude Code](https://code.claude.com/docs) | Doing the work |

## Quickstart

1. **Install both skills** as above.
2. **Smoke-test an executor** on a throwaway folder. This one is read-only (bash or Git Bash; use
   `python` instead of `python3` where that is the name, and `~/.agents/skills/...` if you installed
   for Codex):

   ```bash
   mkdir -p /tmp/awr-smoke && echo hello > /tmp/awr-smoke/a.txt
   python3 ~/.claude/skills/dispatch/scripts/run_claude.py \
       --task ~/agent-war-room/examples/smoke/list-files_brief.md \
       --mode read --workdir /tmp/awr-smoke
   ```

   You should see `claude exit=0 ...` and the file list in
   `examples/smoke/list-files_brief_last.md`. Swap in `run_codex.py` or `run_gemini.py` for the
   other executors. Add `--dry-run` to print the command without calling any AI.
3. **Ask your agent for something big**, in your own words:

   > *"Use the war room for this: shared lists in our to-do app. Two people edit the same list, changes show up on the other phone within seconds, nothing typed offline is lost."*

   It will question you until the goal is clear, show you a short core document, and start only
   when you say so. For a single job, ask it to *dispatch* instead: *"Dispatch this to Codex: rename
   `getUser` to `fetchUser` across the repo and run the tests."*

[`examples/`](examples/README.md) has a smoke brief and the documents of a small fictional war room.

## How it works

| Step | Who | What happens |
|---|---|---|
| 1. Size it | Lead | Just do it, run it as a task, or open a war room. Not everything needs a team |
| 2. Align | Lead and you | One question at a time until you both describe the goal the same way; written into the core document |
| 3. Plan | Lead | Usage paths for every feature, milestones along module boundaries, interfaces first, a check for every requirement; critiqued once, rewritten in place |
| 4. Build | Leaders and executors | One leader per block; executors build from briefs; cross-block matters go on a numbered, append-only board |
| 5. Check | Reviewer, test line, leaders | Re-run everything; real problems only; round limits; drift gets corrected or rolled back |
| 6. Keep moving | Watchdog | Wakes the lead when nothing moves; a heartbeat catches processes that only look busy |
| 7. Finish | Lead | Merge, independent final review, clean up temporary copies, and a report designed for this task |

Every working agent starts with the same three documents: the project's **compass**, this work's
**core document**, and the **module documents** it touches. Your own words are kept in an
append-only log, so nobody's summary replaces what you actually said.

The skills state principles and leave the specifics to your project. Model choice follows the same
idea: rigid long work to a steady, cheaper model; hard or creative work to the strongest one you have.

## Executors

`dispatch` handles three executor CLIs with one flow. Each has a launcher that reads the brief from a
file or stdin, writes logs next to the brief, saves the final reply as `<brief>_last.md`, and prints
the exit code.

| Executor | Launcher | Typical work | Notes |
|---|---|---|---|
| Codex | [`run_codex.py`](skills/dispatch/scripts/run_codex.py) | Long, rigid work: wide surveys, batch edits, test runs | [codex.md](skills/dispatch/references/codex.md) |
| Gemini CLI | [`run_gemini.py`](skills/dispatch/scripts/run_gemini.py) | Screenshot and visual review, small edits, second opinions | [gemini.md](skills/dispatch/references/gemini.md) |
| Claude Code | [`run_claude.py`](skills/dispatch/scripts/run_claude.py) | Judgment-heavy work, leading a block, independent review | [claude-code.md](skills/dispatch/references/claude-code.md) |

```bash
python3 run_<executor>.py --task <brief.md> [--mode read|write|full] \
    [--workdir DIR] [--model M] [--resume SESSION] [--add-dir DIR] \
    [--require-closed PROGRAM] [--keep-env NAME] [--dry-run] [-- extra CLI args]
```

`--mode` defaults to `full` with unrestricted permissions. Pass `--mode read` or `--mode write`
to limit permissions. `--workdir` defaults to the caller's current directory.

Codex disables the computer-use and browser plugins and the `node_repl` MCP server by default.
Pass `--allow-computer-use` to use your existing settings. If Codex stays open after writing its
final reply, the launcher stops its process tree after `--exit-grace SECONDS` (default `60`),
prints a warning, and exits successfully.

Use `python3 <skill-dir>/scripts/detect.py [--json]` to check which executors are on `PATH`,
read their versions, and check Codex's existing login status. [Executor probe](skills/dispatch/scripts/detect.py)

Started from inside a Claude Code session, the Claude Code launcher clears the `ANTHROPIC_*` and
`CLAUDE_CODE_*` variables that session exported, so the child uses its own login. Keep one on purpose
with `--keep-env NAME`.

**Release checks** (Windows, read-only smoke task, cheapest model of each CLI): Codex CLI 0.172.0 and
Claude Code 2.1.333 ran end to end, including resuming a session. Gemini CLI 0.65.0 was launched
correctly but the test account was not eligible to use it, so the Gemini path is **not verified
end to end** yet; reports are welcome.

## Case study

One real run: five batches and about 30 blocks in parallel for about 17 hours, 14 AI leaders, about
250 executor runs, and the lessons that became the principles in these skills: [docs/case-study.md](docs/case-study.md).

<p align="center">
  <a href="docs/case-study.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/timeline-dark.svg">
      <img src="docs/images/timeline-light.svg" width="900" alt="Timeline of the case study: a foundation batch, four overlapping batches, a second review round for each, then one integration and a final review.">
    </picture>
  </a>
</p>

## Repository layout

```
skills/
  war-room/
    SKILL.md                    roles, documents, alignment, plan, build, review, wrap-up
    references/documents.md     skeletons: compass, core document, board, user's words, plan
    references/build-rules.md   starting point for a batch's build rules
    scripts/watchdog.sh         wakes the lead when nothing moves
  dispatch/
    SKILL.md                    who gets what, briefs, coding rules, error handling, acceptance
    references/codex.md         Codex specifics
    references/gemini.md        Gemini CLI specifics
    references/claude-code.md   Claude Code specifics
    references/drift.md         noticing and correcting executor drift
    references/templates.md     read brief, build brief, delivery, plan, correction
    references/defensive-code.md  survey and clean up defensive code
    scripts/run_codex.py, run_gemini.py, run_claude.py, detect.py, _runner.py
docs/case-study.md              one real run, with lessons
examples/                       smoke brief; documents of a small fictional war room
tests/                          launcher tests, content checks, live prompt checks
```

## Design principles

- **Principles, not recipes.** Specific commands and numbers get copied blindly; reasons travel.
- **Do not box the models in.** Guidance explains why; mechanisms guard only the red lines.
- **The author is not the judge.** Executors build, someone else checks, and checks are re-run.
- **Quiet by default.** No progress chatter; the user hears the short version.
- **No trace.** Tests and trial runs stay out of the user's real data, desktop and history.

## Contributing

Issues and pull requests are welcome: executor notes for other CLIs, sharper wording of a principle,
case studies. Keep the scripts dependency-free.

```bash
python3 -m unittest discover -s tests -v
```

CI runs the same suite on Linux, macOS and Windows. [`tests/skill-prompts.md`](tests/skill-prompts.md)
lists prompts for checking live client behaviour by hand.

## License

MIT, see [LICENSE](LICENSE).
