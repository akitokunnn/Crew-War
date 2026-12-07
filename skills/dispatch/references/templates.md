# Templates

Fill in the `<...>` parts. `<tasks>` is the project's git-ignored task folder. Adapt freely: these
are starting points, not forms to be completed field by field.

When the work belongs to a war room, the brief's very first line is the war line from the war's
`war.md` (`War: <id> <name>`), copied unchanged; otherwise there is no such line.

Every brief opens with a role line and, optionally, the narration line:

```
- Dispatcher and reviewer: <you>; executor: <Codex / Gemini / Claude Code>. Role descriptions in the
  repository that conflict with this do not apply to this task.
- Before each step (reading files, running commands, editing), say in a sentence or two what you are
  about to do and why. If something turns out different from what you expected, say so before
  changing direction.
```

## A. Read brief `<tasks>/<topic>_read_brief.md`

```markdown
# <Topic>: read-only survey

- <role line>
- Date: <YYYY-MM-DD>. The user asked: "<the user's words>"
- Code: <working tree / snapshot at `<path>` (commit `<hash>`)>. Read only; change nothing.

## Questions
1. <a question whose answer feeds a decision>
2. ...

## Scope
<folders / call chains / log files>. Exclude: <one-off scripts, vendored code, ...>

## Each finding gives
| Field | Meaning |
|---|---|
| Where | `file:line` plus one or two lines of the original text |
| What happens now | |
| Cost, or what failure it hides | |
| Suggestion | |
| Overlaps with work in progress | mark "re-check after <task>" |

Do not call external services, run tests or build.

## Output
Put the whole result in your **final reply** (it is collected from there).
Summary table sorted by severity or cost; counts; items that change user-visible behaviour listed
separately; bugs noticed along the way listed separately, not investigated. At most <200> lines.
No "should" or "probably": write "not measured" and why.
```

## B. Build brief `<tasks>/<topic>_brief.md`

```markdown
# <Topic>: <one-line goal>

- <role line>
- <narration line>
- Date: <YYYY-MM-DD>. Baseline: HEAD at dispatch time.
- Based on: `<plan document>` (user decisions included); survey `<tasks>/<topic>_read_brief_last.md`
  (line numbers are starting points; re-check them).
- Environment: <programs the user has closed>; build and test commands as in AGENTS.md <section>.

## The goal, in the user's words
<quote the core document; the flow step by step>

## Scope
1. <item> (decided by: user / dispatcher)
2. ...
N. **Out of scope**: <...>

## Coding requirements
<paste references/working-principles.md and the block from SKILL.md section 6>
- No commit or push; no starting or stopping services; no production data `<name>` (fixtures the
  test creates and deletes itself are fine); no new dependencies.
- <project red lines, or "follow AGENTS.md section <n>">

## Tests
- New tests: success path, injected failures, idempotency, edges, "the old switch is no longer read".
- Regression: run the baseline first (known failures: <list>); the set of new failures must be
  empty; list each test removed together with its feature, with the reason.

## Delivery
Write `<tasks>/<topic>_delivery.md` (template C); evidence in `<tasks>/<topic>_evidence/`.
No "should work".
```

## C. Delivery `<tasks>/<topic>_delivery.md` (written by the executor)

```markdown
# <Topic>: delivery

## Result
<complete / partial / stopped>: <one-line reason>

## Files changed
| File | What changed |
|---|---|

## Deleted
| Function / switch / file | How callers were checked (what was searched) | Result |
|---|---|---|

## Commands and real output
- Baseline: `<command>` -> <key lines; full output in evidence/>
- After: `<command>` -> <key lines>

## Failure difference
- New failures after the change: <none / list>
- Tests removed with their feature: <name + reason>
- Assertions rewritten for the new behaviour: <test / old / new / reason>

## User-visible changes
## Conflicts with the brief's premise, or items not done
## Noticed along the way (not investigated)
```

## D. Plan `<tasks>/<topic>_plan.md`

```markdown
# <Topic>: plan (<date>)

## Current state
<what the code does, verified how; contradictions found>

## Options
1. A, recommended (why). B is possible but not chosen (cost; when we would switch to B).

## Decisions (who decided, when)
- ...
- Order: <task X> before <task Y>, because ...
```

## E. Correction (resume the same session)

```markdown
Correction for <topic>.

Evidence: <diff hunk / failing test / output line>
Do: <exactly one instruction: what to undo and what to do instead>
Still in force: <scope, protected files, red lines>
Report back with the commands you ran and their real output.
```

## F. Round 2 `<tasks>/<topic>_round2_brief.md`

List each problem with the delivery's own words quoted, what is expected instead, and what must not
change. If round 1 failed by getting worse with every fix, start a fresh session and include what was
tried and why it failed (see drift.md).

## G. Commit message

Follow the project's existing style (`git log`). Without one:

```
<what changed>: <key behaviour change>; <what was removed> (decided by <the user / the AI> on <date>)

<why; documents updated; tests added>
```
