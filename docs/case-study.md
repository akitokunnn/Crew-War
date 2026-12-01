# Case study: five batches in parallel, about 17 hours

This is one real run of the war-room flow, written up after the fact. The product was a desktop and
web application for coordinating several AI agents. The work was one large iteration: five batches
of changes across the backend, the web front end and the desktop shell, run in parallel by AI agents.
The user aligned with the lead at the start (23 points were agreed) and came back at the end.

The skills in this repository state principles only. This page is where the incidents live: what
went wrong, what we changed, and which principle each lesson became.

All numbers come from the git history, test logs and the batch's own records. Where a count could
not be exact it says "about" and explains how it was counted.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/timeline-dark.svg">
  <img src="images/timeline-light.svg" alt="Timeline over about 17 hours: batch A lays a green baseline and frozen interfaces, then its blocks build in parallel; batches B, C, D and A+ start later and overlap; every batch merges the mainline back in for a second review round; one integration leader merges all of them, runs the full suite, real-AI runs and a walkthrough, then an independent final review." width="100%">
</picture>

In the timeline, **A** is the vertical-slice batch that also laid the foundation, **A+** a small
preferences batch, **B** a large feature batch, **C** a canvas batch and **D** a wrap-up batch.

## The shape of the run

| Measure | Value |
|---|---|
| Wall-clock time | About 17 hours, from the first build brief to all batches merged into the user's trial branch. Alignment before that and a benchmark still to run are not included |
| Batches and blocks | 5 batches, about 30 blocks (A: foundation phase + 5 blocks + a benchmark-prep block + a test line; A+: 2; B: interface stubs + 5 blocks + a test line; C: 7; D: 6 + a full walkthrough), then one integration |
| People | 1 user, at the start and the end. Everyone else was an AI |
| Lead | 1 main session: talks to the user, starts leaders, reads results, does no long tasks |
| Leaders | 14, one per block or batch (including one per test line, one for the integration and one for a side chore in another repository) |
| Narrator | 1, collecting evidence from the start and writing the report at the end |
| Executor runs | At least 242, about 250 (mostly Codex: builds, tests, screenshots, real-model trials). Counted from the dispatch logs that still exist; re-dispatching the same brief overwrites its log, so the real number is higher. Per batch: A about 114 (19 for its integration, 18 for its test line), A+ 17, B 38, C 27, D 37, final integration 9 |
| Visual reviews | About 10, by a model from another vendor (counted from the saved review texts) |
| Reviewer rounds before a block passed | Mostly 2 to 3; 5 for the frozen interface stubs; 1 to 2 more after each batch's second round |
| Final review | Batch A: 3 rounds, none passed; under the "at most 3 rounds" rule the remaining issues went into the report and it merged anyway. Integration: 2 rounds; round 1 found 4 must-fix problems, round 2 passed |
| Merge conflicts | About 64 (units differ: some were counted per conflict, some per file). The integration merged four batches in turn with 0, 1, 18 and 16 conflicts; batch B's internal merge had 24 conflicting files |
| Problems visible only after merging | 3, fixed at integration (see below) |
| Times the user stepped in mid-run | 3, each to stop something that crossed a red line (lessons 2 to 4) |
| Output | 164 commits merged (115 of them not merge commits), 605 files, +52,140 / −27,122 lines |

### Tests, before and after

| Suite | Before | After |
|---|---:|---:|
| Backend unit tests | 3,163 (12 failing) | 3,369 (0 failing, 10 skipped) |
| Web unit tests | 517 (8 failing) | 597 (0 failing) |
| Desktop unit tests | 268 (0 failing, 1 skipped) | 273 (0 failing, 1 skipped) |
| Smoke suites | 35 (then aborted) + 49 | 64 + 49 |
| Batch A end-to-end acceptance (written from the requirements first, then fixed until green) | 8 / 93 passing when written | 93 / 93, plus 15 external checks |
| Batch B end-to-end | — | 39 backend + 9 UI |

Every block that changed how an AI behaves also got a real run with a mid-sized model in an isolated
environment. Batch B's full-path trial took both agent CLIs from opening a room to "report waiting for
the user's approval".

### How it was organized

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/flow-dark.svg">
  <img src="images/flow-light.svg" alt="Roles and information flow: the user talks only to the lead at the start and the end; the lead starts leaders; leaders brief executors and re-run their results; a reviewer checks every block; a watchdog wakes the lead when nothing moves." width="100%">
</picture>

1. **Alignment.** The lead questioned the user until the goal was the same in both heads, then wrote
   the core document and the plan: usage paths for every feature, milestones cut along module
   boundaries, and acceptance checks. Another agent critiqued the plan once; the plan was rewritten
   in place.
2. **Foundation first.** The first batch did two things before any feature work: it made the test
   suite fully green, and it froze eight interface agreements between modules as stub code that every
   block could build against. Both passed an independent reviewer. Every block then started from that
   one commit.
3. **Parallel blocks.** Each block had its own leader, its own git worktree and branch, and its own
   files. Leaders surveyed with executors, spot-checked the surveys, wrote build briefs, re-ran the
   tests themselves and sent work back when the numbers did not hold. A separate test line wrote
   end-to-end tests from the usage paths alone, without reading the implementation.
4. **Second round.** When each batch finished, it merged the latest mainline back in, resolved its
   own conflicts, and went through the reviewer again, so integration would start from batches that
   were already current.
5. **Integration.** One integration leader merged the batches in a fixed order, ran the full suites,
   ran real-AI end-to-end paths with two different agent CLIs, had an executor walk through the whole
   product taking screenshots, and passed it all to an independent final reviewer. Its first round
   found 4 must-fix problems; the second round passed.

### How merge conflicts were handled

- **Hot files had one owner.** A handful of files that every block needed (the schema, the central
  dispatcher, the prompt catalogue) were owned by the foundation leader. Other blocks did not edit
  them; they posted function-level patches on the board, and the owner applied them.
- **No shared files between blocks** otherwise; the plan assigned every file to one block.
- **The merge rule** was the same everywhere: keep what each side added; where the same spot had an
  old and a new way of doing something, keep the new one. Every merge was followed by the relevant
  tests, and conflicts the rule could not settle went to the leader, not the executor.
- The integration merged the four batches one at a time (0, 1, 18 and 16 conflicts), running the
  tests after each merge before taking the next one.

### What only showed up after merging

Each batch passed its own reviewer and its own tests, and still three problems appeared only once the
batches were merged. In one case, a batch had tightened where AI executions may be started (only
inside a task), and the other batch's two new AI roles, which started outside a task, could no
longer start at all. Neither batch was wrong on its own terms; the conflict existed only in the
combination. This is the reason the flow ends with a full integration, the full test suites and an
independent final review of the whole product, not just a sum of block-level passes.

## Lessons, and the principle each one became

### 1. A reviewer without a round limit keeps finding new ways to cheat

The test line's reviewer kept failing the end-to-end suite round after round. Early rounds found
real gaps. Later rounds were mostly about adversarial forgery: "a malicious agent could fake this
evidence file". Each fix invited a cleverer counter-example, and the test line spent six rounds
on it while the product blocks waited for a stable suite.

The lead stopped it: fix contract mismatches, false rejections and anything a real run would hit;
record deliberate forgery as a known limitation; no further rounds.

**Principle:** the reviewer looks only for real problems, has a round limit, and a re-review checks
only the previous round's must-fix items. (war-room, section 5)

### 2. The fast tier was on by default, and the quota went with it

The executor CLI's configuration had the priority ("fast") service tier switched on. Every
background run inherited it, and with many executors running in parallel the usage allowance drained
far faster than planned. The user asked for it to be turned off mid-run.

**Principle:** do not switch on premium or fast tiers unless the user asked; background work
multiplies cost quietly. The Codex launcher now pins the normal tier unless `--fast` is passed.
(dispatch, section 2)

### 3. Test windows popped up on the user's desktop

A screenshot script started a desktop window that crashed. The crash raised an error dialog on the
user's real desktop, and the process did not exit. The user, who was doing other work, kept getting
interrupted.

A shared guard went into every script that opens a window: windows never show or take focus, error
dialogs go to stderr instead, and an uncaught error exits with a non-zero code. Browser-based
walkthroughs moved to a browser the user had approved for automation.

**Principle:** tests and screenshots do not disturb the user's desktop: hidden windows, no dialogs,
everything closed afterwards. (dispatch, section 10; war-room build rules)

### 4. Trial runs wrote into the user's real session history

Real-AI trials ran in an isolated application home, but the agent CLI they launched still wrote its
own session files into the user's real configuration folder. 145 test sessions ended up in the
user's history before anyone noticed.

The fix was to give each trial its own temporary config directory holding only a copy of the
credentials file, delete it afterwards, and check the real folder for new entries.

**Principle:** tests and trial runs leave no trace in the user's real environment; isolate every
place a tool writes, not only the one you thought of. (dispatch, section 10 and the executor references)

### 5. Too many hard gates, and too small a model for trials

The first plan added mechanical gates for many things the agents were supposed to do. Real-AI
trials, run on the smallest models, then failed in ways that were about the model's ability rather
than the design, which pushed toward even more gates. Mid-run, the gates were cut back to the red
lines only, guidance was rewritten as reasons and goals, and trials moved to the model sizes people
actually use.

**Principle:** do not box the models in. Rules state reasons; mechanisms guard only red lines; a
model that occasionally does not follow is a known limitation, not a reason for a new rule.
Choose trial models that match real use. (war-room, sections 1 and 8)

## What the user saw

At the start: a round of questions, the core document's short version, and an approval.
In between: three interventions, each one by the user to stop something that crossed a red line;
each became a red line in the rules on the spot.
At the end: a report built for this release, with the conclusion on the first screen, what the AI
decided on the user's behalf, a few things to try by hand, and where the code is.
