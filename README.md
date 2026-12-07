<p align="center">
  <img src="assets/logo.svg" width="104" alt="Crew-War logo: a round table with a lead seat linked to three seats">
</p>

<h1 align="center">Crew-War</h1>

<p align="center">
  <b>Agent skills that let a crew of AI agents carry software work from "here is what I want" to a report you approve.</b><br>
  You align at the start and look at the result at the end. In between, the work runs itself, and nothing counts as done until someone other than its author has re-run it.
</p>

<p align="center">
  <a href="https://github.com/akitokunnn/Crew-War/actions/workflows/ci.yml"><img src="https://github.com/akitokunnn/Crew-War/actions/workflows/ci.yml/badge.svg" alt="Skill checks"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ea44f" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#three-sizes-of-work">Three sizes</a> ·
  <a href="#the-skills">Skills</a> ·
  <a href="#examples">Examples</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="README.zh-CN.md">中文</a>
</p>

---

Crew-War is three skills for Claude Code, Codex and any other client that loads agent skills. They
are written procedures your coding agent follows, plus a few small launcher scripts. There is no
server and no framework to run.

| Skill | What it is for |
|---|---|
| [`crew-mission`](skills/crew-mission/SKILL.md) | One job, one session, seen through: align, build, check, hand over, wrap up after you approve |
| [`war-room`](skills/war-room/SKILL.md) | Big work split into blocks that run in parallel, with a reviewer and a watchdog |
| [`dispatch`](skills/dispatch/SKILL.md) | Hand work to Codex, Gemini CLI or Claude Code as an executor, and accept it only after re-running it |

## Install

Copy all three folders from `skills/` into your client's skills folder. `crew-mission` and
`war-room` rely on `dispatch` for handing out work, and on each other for shared rules.

```bash
git clone https://github.com/akitokunnn/Crew-War.git ~/Crew-War

# Claude Code (personal scope)
mkdir -p ~/.claude/skills
cp -r ~/Crew-War/skills/* ~/.claude/skills/

# Codex (personal scope)
mkdir -p ~/.agents/skills
cp -r ~/Crew-War/skills/* ~/.agents/skills/
```

| Client | Project scope | Personal scope | Invoke |
|---|---|---|---|
| Claude Code | `.claude/skills/<skill>` | `~/.claude/skills/<skill>` | `/crew-mission`, `/war-room`, `/dispatch`, or just describe the work |
| Codex | `.agents/skills/<skill>` | `~/.agents/skills/<skill>` | `$crew-mission`, `$war-room`, `$dispatch`, or just describe the work |

Use symlinks (`ln -s`) instead if you want `git pull` to update the installed skills. On Windows,
copy the folders with Explorer or `Copy-Item -Recurse`. Deleting the folders uninstalls them. See
[Claude Code skills](https://code.claude.com/docs/en/skills) and
[Codex skills](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills).

**Requirements**: Python 3.9+ (launchers, standard library only), Git, Bash for the watchdog (Git
Bash on Windows), and at least one executor CLI you are signed in to:
[Codex](https://github.com/openai/codex), [Gemini CLI](https://github.com/google-gemini/gemini-cli)
or [Claude Code](https://code.claude.com/docs).

## Three sizes of work

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/tiers-dark.svg">
    <img src="docs/images/tiers-light.svg" width="900" alt="Three sizes of work. Just do it: a question, a small fix, or work already aligned step by step. Crew mission: one job worth writing down; align with a mission doc, build, check, hand over unmerged, wrap up after you approve. War room: several blocks in parallel; align, plan, a leader per block, reviewer and watchdog, final review. Dispatch serves both crew missions and war rooms.">
  </picture>
</p>

The agent picks the size first and tells you which in a line; your call wins.

| Size | Pick it when | What you do |
|---|---|---|
| **Just do it** | A question, a small fix, or work you have already aligned with the agent bit by bit in the conversation | Ask; read the result: what was done, whether it is fixed and tested, whether it is finished |
| **Crew mission** | One job worth writing down: a feature, a stubborn bug, reworking one module | Align at the start; try it and approve it at the end |
| **War room** | Several blocks that need their own leaders and run in parallel for hours or days | The same; in between, asked only in five cases |

## The skills

### crew-mission: one session owns one job

You talk to one session. It opens a **mission doc** as soon as alignment starts and keeps it current
while you talk: the vision in your words, the main line it must not drift from, what is decided and
what is not wanted. It asks whatever it needs, each question with a suggested answer, until you both
describe the goal the same way, and starts when you agree.

Then it runs straight through. A **progress file** records when each stage finished and what it
produced. Long work goes to executors, chosen by the kind of work: through the app's own
workers if the app you use has them, otherwise through `dispatch`. The session
re-runs everything itself and has an independent agent review anything beyond a small change.

When the checks are done (its own tests, the independent review, a real-AI run if AI behaviour
changed) it hands the work over as it is, unmerged, with a **report** written for this job: the
conclusion first, what the AI decided for you, how it was tested, and where to open it to try it
right now. The hand-test list holds only what the AI could not test itself, ideally with a build
you can try right away. Only you close a mission: if you are not happy, say so in a sentence and it
keeps working. Once you approve, it wraps up on its own: merges, pushes, removes the branch or
worktree and temporary files, and tells you it is done.

Git stays out of your way. You see three states: in progress, waiting for you to check, done; no
branch names or commit ids unless you ask. A small job is simpler still: the agent merges and pushes
it itself and tells you the result.

Running several missions at once? One main session can act as **coordinator**: you align with each
mission session yourself; the coordinator then watches them to the end, nudges any that stall, and
checks each result against its mission doc.

### war-room: big work, a team, you at both ends

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
    <img src="docs/images/flow-light.svg" width="900" alt="How the war room works: you talk to the lead at the start and at the end; the lead starts leaders; leaders brief executors and re-run their results; a reviewer checks every block; a watchdog wakes the lead when nothing moves.">
  </picture>
</p>

The main session is the **lead**: it aligns with you exactly as a crew mission does, writes the plan
(usage paths for every feature, milestones along module boundaries, interfaces first, a check for
every requirement), and starts one **leader** per block. Leaders brief executors and re-run their
results. An independent **reviewer** looks only for real problems, with a round limit. A
**watchdog** wakes the lead when nobody is working and nothing was delivered. A separate **test
line** writes end-to-end tests from your usage paths without reading the implementation.

Once aligned, you are asked only in five cases: the agents cannot agree, something is irreversible,
it costs money, it faces the outside world (a release, a message; not the routine pushes), or it would reverse a
direction you set. The rest is decided for you and listed in the report. After the final review the
work is handed to you untouched; once you say it is fine, the lead merges, pushes and cleans up every
block's branch and worktree.

### dispatch: executors whose "done" is checked

`dispatch` is how both of the others hand out work, and it does not need you there: the session that
aligned with you, or one of its leaders, works from the aligned documents and asks that main session,
not you, when something is unclear. It writes a brief (the goal
quoted from the mission doc, numbered scope, red lines, coding principles), launches an executor in
the background, and accepts nothing it has not re-run. The one time it asks you is on first use: it
detects the executor CLIs on your machine and asks which to use for what, including a cheap and a
mid-tier model for real-AI trial runs.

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

- The brief goes in on stdin; the final reply lands in `<brief>_last.md`, logs next to it, and the
  exit code is printed last.
- `--mode` defaults to `full`; pass `read` or `write` to sandbox. `--workdir` defaults to the
  caller's directory.
- Codex runs with the computer-use and browser plugins and the `node_repl` MCP server off unless
  `--allow-computer-use`; if it stays open after its final reply, its process tree is stopped after
  `--exit-grace` seconds (default 60).
- Started from inside Claude Code, the Claude Code launcher clears the parent's `ANTHROPIC_*` and
  `CLAUDE_CODE_*` variables so the child uses its own login (`--keep-env NAME` keeps one).
- `python3 <skill-dir>/scripts/detect.py [--json]` lists the executors on `PATH`, their versions and
  Codex's login state.

Every build brief also carries the
[working principles](skills/dispatch/references/working-principles.md): think before writing,
simplest thing that works, surgical changes, goal-driven, modular. The first four are adapted from
[andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills).

**Release checks** (Windows, read-only smoke task, cheapest model of each CLI): Codex CLI 0.172.0 and
Claude Code 2.1.333 ran end to end, including resuming a session. Gemini CLI 0.65.0 launched
correctly but the test account was not eligible to use it, so the Gemini path is **not verified end
to end** yet; reports are welcome.

## Examples

**Try an executor** on a throwaway folder (read-only; use `python` where that is the name, and
`~/.agents/skills/...` if you installed for Codex):

```bash
mkdir -p /tmp/awr-smoke && echo hello > /tmp/awr-smoke/a.txt
python3 ~/.claude/skills/dispatch/scripts/run_claude.py \
    --task ~/Crew-War/examples/smoke/list-files_brief.md \
    --mode read --workdir /tmp/awr-smoke
```

You should see `claude exit=0 ...` and the file list in `examples/smoke/list-files_brief_last.md`.
Add `--dry-run` to print the command without calling any AI.

**Then just describe the work** in your own words:

| You say | What happens |
|---|---|
| *"Add CSV export to the reports page. See it through, I'll look at the result."* | A crew mission: a few questions, a mission doc, then the work to try and a report |
| *"Use the war room: shared lists in our to-do app, changes show up on the other phone within seconds, nothing typed offline is lost."* | A war room: alignment, a core document you agree on, leaders per block |
| *"Dispatch this to Codex: rename `getUser` to `fetchUser` across the repo and run the tests."* | One brief, one executor run, re-checked before you hear "done" |

[`examples/`](examples/README.md) has the smoke brief and the documents of a small fictional war
room. [docs/case-study.md](docs/case-study.md) is one real run: five batches, about 30 blocks in
parallel over about 17 hours, and the lessons that became these principles.

<p align="center">
  <a href="docs/case-study.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/timeline-dark.svg">
      <img src="docs/images/timeline-light.svg" width="900" alt="Timeline of the case study: a foundation batch, four overlapping batches, a second review round for each, then one integration and a final review.">
    </picture>
  </a>
</p>

## FAQ

**Do I need a particular tool or app?**
No. The skills talk about a main session and separate sessions; anything that can run several agent
sessions works, for example a Claude Code main session with sub-agents or other sessions.

**Will the agent keep asking me things?**
While aligning, yes: it asks whatever it needs, with suggested answers, and waits for your answer
before going on. Once the work is aligned and running, it comes back only in the five cases above.

**Which models does it use?**
Whatever you set on first use. The rule of thumb: long, rigid work to a cheaper, steady model; hard
or creative work to the strongest you have. No model names are pinned in the skills.

**When is a job "done"?**
A small job, when the agent finishes it; it merges and pushes it itself. A crew mission or war room,
only when you approve it. Until then the work waits, unmerged, where the report says you can try it;
if you are not happy, say so in a sentence and it keeps going.

**What happens to my git history?**
You do not have to look at it. In a large repository the default is one short-lived branch per job
in your main working folder; a worktree only when code must change in parallel, kept in an ignored
temporary folder inside the project. Uncommitted changes of yours are never switched away or
touched. After you approve, the AI merges, pushes and removes everything the job left in git; it
only tells you about branches or worktrees nobody can account for.

**Does a change to an AI's behaviour get tested for real?**
Yes. After the automated tests, it gets one real run with a cheap model (a mid-tier one when the
behaviour is hard) in an isolated home and work folder, and the report says what the AI actually did.

## Repository layout

```
skills/
  crew-mission/
    SKILL.md                      sizes, alignment, progress, git, delivery, coordinator
    references/mission-files.md   mission doc and progress file skeletons
  war-room/
    SKILL.md                      roles, plan, build, gates, watchdog, wrap-up
    references/documents.md       war marker, compass, board, user's words, plan, leader brief
    references/build-rules.md     starting point for a batch's build rules
    scripts/watchdog.sh           wakes the lead when nothing moves
  dispatch/
    SKILL.md                      who gets what, briefs, coding rules, acceptance
    references/working-principles.md  principles pasted into every build brief
    references/templates.md       read brief, build brief, delivery, plan, correction
    references/drift.md           noticing and correcting executor drift
    references/defensive-code.md  survey and clean up defensive code
    references/codex.md, gemini.md, claude-code.md   executor specifics
    scripts/run_codex.py, run_gemini.py, run_claude.py, detect.py, _runner.py
docs/                             case study and figures
examples/                         smoke brief; documents of a small fictional war room
tests/                            launcher tests, content checks, live prompt checks
```

## Design principles

- **Principles, not recipes.** Specific commands and numbers get copied blindly; reasons travel.
- **Do not box the models in.** Guidance explains why; mechanisms guard only the red lines.
- **The author is not the judge.** Executors build, someone else checks, and checks are re-run.
- **Quiet by default.** No progress chatter; you hear the short version.
- **No trace.** Tests and trial runs stay out of your real data, desktop and history.

## Contributing

Issues and pull requests are welcome: notes for other executor CLIs, sharper wording of a principle,
case studies. Keep the scripts dependency-free.

```bash
python3 -m unittest discover -s tests -v
```

CI runs the same suite on Linux, macOS and Windows. [`tests/skill-prompts.md`](tests/skill-prompts.md)
lists prompts for checking live client behaviour by hand.

## License

MIT, see [LICENSE](LICENSE).
