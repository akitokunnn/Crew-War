---
name: dispatch
description: Hand work to another AI coding CLI (Codex, Gemini CLI or Claude Code) as an executor, then verify the result yourself. Covers who gets which job, how to write the brief, coding and error-handling rules for the executor, launching in the background, acceptance by re-running, correcting drift and sending work back. Use when a task is large, mechanical or parallel enough to delegate; when the user says "dispatch", "hand this to Codex / Gemini / Claude", "write a brief", "have another agent do it" (in Chinese: 派活、给执行方写任务书、交给 Codex / Gemini); or when you need a wide read of code or logs and only want the conclusion.
---

# Dispatch: one dispatcher, several executors

You are the **dispatcher**: the session that has understood the request, usually the main session
that aligned with the user, or a leader working for it. You own every judgment call, write the
brief, and accept or reject the result. An **executor** is another AI CLI that does bounded work
from a written brief and reports back. The executor's report is a claim; your own re-run is the
evidence.

If the app you work in has its own way to start workers or sub-sessions, the calling skill may
prefer it; this skill's launchers are for working with the coding CLIs directly. The brief,
acceptance and drift rules below apply either way.

The user does not need to be present. You work from what the main session already aligned with them
(a crew mission's mission doc, a war room's core document and plan). What you and the executors
cannot settle from those, you ask the main session, not the user; the main session decides whether
it is one of the few things that go back to the user.

The user's and the project's own rules come first (CLAUDE.md, AGENTS.md, memory, personal notes).
Where they disagree with this skill about confirmations, commits, pushes or sign-offs, follow them.

Executor specifics (commands, login, sandbox, sessions) live in `references/<executor>.md`.
Brief and delivery templates are in [references/templates.md](references/templates.md).

## 0. First use on this computer

This is the one part of the skill that talks to the user directly: it sets up the computer, not a
task. Your settings for this skill live in `~/.crew-war/dispatch.md`. Read it before every dispatch.
If it does not exist, set it up before the first launch:

1. Run `python <skill-dir>/scripts/detect.py` and show the user, in a few lines, which executor CLIs
   are installed, their versions, and what is known about their sign-in.
2. Ask the user to confirm, in one message, each question with your suggested answer:
   - **Executors**: which of the detected CLIs to use, and whether each is signed in. A CLI that is
     missing or signed out is left out until the user installs it or signs in themselves.
     If the user reaches an executor through a launcher of their own (a company gateway, a
     wrapper with its own sessions), record that launcher's commands and habits in the file and
     use it instead of the bundled one for that executor.
   - **Models**: for each kind of job (long rigid work, hard or creative work, visual review) which
     executor, model and reasoning effort to use by default, and whether premium or "fast" service
     tiers may ever be used.
   - **Real-AI runs**: one cheap model and one mid-tier model for trial runs of changes to how an
     AI behaves (section 10), and what to use instead when that executor is unavailable.
   - **Red lines**: what executors must never touch on this computer: real data folders, running
     instances, accounts, programs to close before a build.
3. Write the answers to `~/.crew-war/dispatch.md` as short Markdown sections (Executors,
   Models, Red lines, Defaults), then tell the user where the file is and that they can edit it or
   ask you to change it.

The defaults, written into the file's Defaults section as two lines: executors run with full
permissions (`--mode full`), and they work in the same directory as you, the dispatching agent.
Boundaries go into each brief (a read-only task says "read-only" there) and are checked in your
review of `git status` and `git diff`. Pass `--mode read` or `write` only when the user or the
project asks for a sandbox; on some systems those sandboxes block shell commands altogether.

The user's and the project's rules still come first; the settings file only fills in what they do
not say. Ask again only when the file is missing or the user wants to change it.

## 1. Roles

| Role | Does | Does not |
|---|---|---|
| Dispatcher (you) | Work from the aligned request and documents, split the work, decide order and scope, record decisions, write briefs, launch, re-run and accept, commit | Ask the user about the task (ask the main session); change what the user decided; accept an executor's word as proof |
| Executor | Read widely and summarize with `file:line` evidence; or build from a brief: edit code, write tests, run builds and tests, write a delivery note | Commit or push; start or stop production services; touch production data; add dependencies; change architecture contracts; decide business rules |

Splitting, ordering, scope and the acceptance bar stay with the dispatcher. An executor that finds
the brief's premise wrong stops and says so in its delivery; it does not redesign the task.

## 2. Who gets which job

Pick by the work, not by habit, and say which you picked and why.

- **Long, rigid, quota-hungry work** (wide reads, batch edits, running test suites, taking many
  screenshots) goes to whichever executor has the most headroom and is steady at following a
  precise brief. A cheaper, stable model is usually right here.
- **Hard or creative work** (a stubborn root cause, critiquing a plan, design trade-offs) goes to the
  strongest model you have, with more reasoning effort.
- **Visual review** (judging screenshots for layout and taste) suits an executor with strong vision,
  in a fresh one-off session per review.
- Keep understanding and judgment for yourself. Nobody should have to read an executor's raw
  output: whoever you report to gets your short summary.
- Do not switch on premium or "fast" service tiers unless the user asked. Background work
  multiplies cost quietly.
- Start from the models in the user's settings file (section 0). Do not pin a model or effort level
  in a project's long-lived rules; choose per task by difficulty.

## 3. Reading: what you read and what you delegate

Your context is for judgment. Read yourself what a decision depends on: entry points, the key call
chain, the interface you will change and its direct callers, files the aligned documents name.

Delegate a read when it clearly spans more than a handful of files, or when you only need the
conclusion: "list every place that does X", long logs, large specs, third-party source.

A read brief states numbered questions that each feed a decision, the scope and exclusions, the
fields each finding must carry (`file:line`, a line or two of the original text, what happens,
the conclusion) and a length cap. **Before using the result, open two or three of the most
important findings yourself.** If one does not match, send the whole read back or narrow it.

Reads and builds can run in parallel only when the build does not touch the files being read;
otherwise read from a snapshot (`git worktree add --detach <ignored-dir>/<name> <commit>`, in the
place crew-mission section 3 gives for worktrees, removed when the read is done).

## 4. The life of one request

1. Start from the aligned request: the mission doc or core document, the plan, and the user's
   decisions recorded there. Quote them; do not ask the user again.
2. Read the key parts; delegate the wide reads.
3. Where the code leaves a real choice, pick with a reason and record it as decided by the AI. If a
   choice would change what the user agreed, or you cannot tell, ask the main session.
4. For risky or tangled changes, run a read-only survey first and spot-check it.
5. Write the plan, recording each decision with who made it and when, then the build brief.
6. Launch; wait for the completion notice.
7. Accept (section 8) or send back (section 9). Commit only this task's files.

Decisions are written down where they will be read again (the plan, the brief, the commit
message), never left only in chat. Tasks that touch the same files or the same chain run one after
another, not in parallel. What cannot be measured is written as "not measured" with the reason.

## 5. Writing the brief

Keep briefs and outputs in a git-ignored task folder inside the project (check `.gitignore`; ask the
main session if there is none). Name files by what they are about (`checkout-retry_brief.md`), not by number; a
second round adds "round 2" to the name.

Every brief carries:

- **The war line first**, when the work belongs to a war room: the `War: <id> <name>` line from the
  war's `war.md`, copied unchanged (war-room skill, section 5). Other work has no such line.
- **A role line**: who dispatches and reviews, who executes, and that conflicting role descriptions
  in repository docs do not apply to this task.
- **The goal in the user's words.** Quote the source document; do not paraphrase the vision.
- **Scope**: numbered items, each marked with who decided it (user or dispatcher), and an explicit
  "out of scope" list.
- **Permissions and red lines**: no commit or push, no production data or processes, no new
  dependencies; temporary fixtures the test creates and deletes itself are fine (say so, or the
  executor will over-read "don't touch the database").
- **The coding requirements and error-handling principles below**, pasted, not referenced.
- **Tests**: run the baseline before changing anything and list known failures; new tests cover the
  success path, injected failures, idempotency and edges; the set of new failures must be empty.
- **Delivery**: what to write and where (template C), and the ban on "should work" conclusions.
- Optionally: "Before each step, say in a sentence what you are about to do and why." It makes the
  log readable when you need to find where things went wrong.

Line numbers from an earlier survey are starting points; tell the executor to re-check them.

## 6. Coding requirements (the default stance; paste into every build brief)

Paste two blocks: the working principles in
[references/working-principles.md](references/working-principles.md) (think first, simplest thing,
surgical changes, goal-driven, modular), and the requirements below.

The requirements suit code whose callers you control. A library or service with outside users may need
compatibility layers or configuration switches on purpose: take the stance from the project's
rules; for a new project the main session settles it once and records it there.

```
- No defensive code: no silent fallbacks (quietly returning empty, a default, or early on error),
  no default-value fallbacks, no compatibility switches, no environment-variable overrides.
- No new broad catches ("catch everything and carry on"), except ones the brief lists by name;
  those must log the error type and message.
- When a new path replaces an old one, delete the old one entirely (functions, switches, scripts and
  tests that existed only for it). List the deletions and how you checked for callers. No
  "just in case" branches.
- Change only the items listed in the brief and their direct callers.
- If the code contradicts the brief's premise (e.g. the "fallback" to delete is actually the main
  path), stop and write it in the delivery. Do not decide on your own.
- Architecture gate: changes to data models, storage formats, protocols or module boundaries
  beyond what the plan states: stop and propose first.
```

Coding agents add defensive code by instinct; look for it specifically when reading the diff.
Which checks look defensive but are there for correctness is project knowledge: keep a short note
per stack (see [references/defensive-code.md](references/defensive-code.md)).

## 7. Error-handling principles (the default stance; the project's rules can say otherwise)

1. **An error before the main result is produced fails the run, with the real cause.** No
   "carry on without the missing piece". The only allowed degradation is one the design names,
   and it warns loudly with the error type and message.
2. **An error in background work after the main result is delivered leaves the result alone.**
   Mark the background job failed and retryable, with the real cause. Do not roll back what was
   delivered or resend the main request.
3. **No implicit fallbacks**: not from local to remote, not from the new path to the old one.
4. **Failing to write a log or diagnostic file does not stop the main flow**: print one line with
   the cause and carry on.
5. **Fixed error codes are fine, but always with the real cause attached.** Never print secrets,
   auth headers or full request bodies.
6. **Lower layers report errors truthfully**; callers decide using rules 1 and 2.
7. **One writer per fact.** A human's non-standard manual edit is not something the program papers over.

## 8. Launching

Each executor has a launcher in `scripts/` (Python 3.9+, standard library only):

```bash
python <skill-dir>/scripts/run_codex.py  --task <brief.md> [--mode read|write|full] [options]
python <skill-dir>/scripts/run_gemini.py --task <brief.md> [--mode read|write|full] [options]
python <skill-dir>/scripts/run_claude.py --task <brief.md> [--mode read|write|full] [options]
```

- The brief goes to the CLI on stdin (`--task -` reads it from your stdin), so non-ASCII text never
  travels as a command-line argument.
- Outputs land next to the brief: `<brief>_last.md` (the executor's final reply; a read task's
  answer is here), `<brief>_<executor>.log` and `<brief>_<executor>.err.log`.
- The last lines printed are `<executor> exit=<code> ...`, `session=<id>`, and the output paths.
- `--mode` defaults to `full` (no sandbox, everything auto-approved); `read` (no edits) and `write`
  (edits inside the work directory) are there when a task needs them. Boundaries beyond that live in
  the brief and are checked in your review of `git status` and `git diff`.
- The executor works in your current directory unless you pass `--workdir`; launch from the
  directory (or worktree) you are working in.
- Common options: `--workdir`, `--model`, `--resume <session>`, `--add-dir`, `--require-closed
  <program>` (refuse to start while, say, an IDE holds the build output), `--dry-run`; anything after
  `--` goes to the CLI unchanged.

Run launchers as background shell jobs with a generous timeout, then wait for the completion
notice. Do
not poll the log or sleep in a loop; look once if someone asks how it is going. If your client has
no background completion notice, run the launcher in the foreground with a long timeout, or check
once per turn whether it is still running (the war-room watchdog's `--once` mode does this). Give the
background job a description that names the executor and the task, so a list of running jobs reads
at a glance.

Before launching: note `git status` (so you can tell this task's changes from others'), and make
sure programs that lock files the executor must rebuild are closed (the project's notes say which;
if one is open and it is not yours, ask the main session).

## 9. Acceptance, correction, sending back

**Accept only what you re-ran.**

- Re-run the build and the relevant tests yourself; compare failures before and after. The numbers
  in a delivery note are the executor's claim.
- Read the diff: changes outside scope, new defensive code, deletions that are not really gone,
  edits inside red-line areas.
- Compare `git status -uall` with the pre-launch state and commit only this task's files; someone
  else may be writing in the same repository.
- For screenshots and generated artifacts, look at them yourself.

**Correct or send back.**

- A small, clear miss: resume the same session (`--resume`; Codex needs `--keep-session` on the
  first run) with a short correction: the evidence
  (diff hunk, failing test, output line), exactly one instruction, and the invariants restated.
- A larger miss: write a round-2 brief that lists each problem and quotes the delivery's own words.
- When the executor drifts (scope creep, gamed tests, fix-forward spirals, premature "done"), follow
  [references/drift.md](references/drift.md).

## 10. Tests and trial runs leave no trace

- Tests and trial runs never touch the user's real data, real running instances or real desktop:
  windows stay hidden or off-screen, errors do not pop dialogs, processes started for a test are
  stopped by the test, and only by their own recorded process ids.
- Anything that would otherwise write into the user's real environment (session history, app
  state, config) gets a temporary home or config directory. Copy in only the credential file it
  needs, and delete the copy afterwards.
- A change that alters how an AI behaves (a prompt, a tool, a workflow, a skill) gets one real run
  in such an isolated environment after the automated tests: a temporary home and work folder, and
  the CLI's own config folder pointed somewhere temporary. A cheap model is enough for most runs;
  use a mid-tier one when the behaviour is hard and a cheap model would only show its own limits.
  Take both from the Real-AI runs item in the settings file (section 0) rather than pinning names. Report the model used, what
  the AI actually did, and where it differed from what you expected.

## 11. Setting up a new project

1. The project's AGENTS.md (or equivalent) states build and test commands, red lines, read-only
   areas and environment notes. Fill the gaps first, through the main session; briefs then cite it instead of
   repeating it.
2. Create the ignored task folder.
3. Agree on which programs must be closed before a build.
4. Settle the error-handling principles once (the main session decides, with the user if it must)
   and record them in the project.
5. Smoke test each executor you will use: a read-only task such as "list the files in this folder".
   Check that non-ASCII text survives, that the completion notice arrives, that `_last.md` exists and
   that the working tree is unchanged.
