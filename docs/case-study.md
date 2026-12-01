# Case study: five batches in parallel, a day and a half

This is one real run of the war-room flow, written up after the fact. The product was a desktop and
web application for coordinating several AI agents. The work was a planned release: five batches of
changes across the backend, the web front end and the desktop shell, run in parallel by AI agents
with the user present at the start and at the end.

The skills in this repository state principles only. This page is where the incidents live: what
went wrong, what we changed, and which principle each lesson became.

> Numbers marked `{{TBD}}` will be filled in from the batch records once the batch is closed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/timeline-dark.svg">
  <img src="images/timeline-light.svg" alt="Timeline: batch A lays a green baseline and frozen interfaces, then five blocks build in parallel; batches A+, B, C and D start later and overlap; every batch merges the mainline back in for a second review round; one integration leader merges all of them, runs the full suite, real-AI runs and a walkthrough, then an independent final review." width="100%">
</picture>

## The shape of the run

| Measure | Value |
|---|---|
| Wall-clock time | {{TBD}} hours, start to final review |
| Batches | 5 (one foundation batch, four that branched from it) |
| Leaders | {{TBD}} block leaders, 1 test-line leader, 1 integration leader |
| Executor runs dispatched | {{TBD}} (surveys, builds, fixes, screenshots, real-AI trials) |
| Reviewer rounds per block | {{TBD}} median, {{TBD}} maximum |
| Final review rounds | {{TBD}} |
| Board entries | {{TBD}} |
| Tests at the end | {{TBD}} backend, {{TBD}} web, {{TBD}} desktop, plus {{TBD}} end-to-end |
| Merge conflicts at integration | {{TBD}} files |
| Times the user was asked to decide mid-run | {{TBD}} |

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
   suite fully green, and it froze the interfaces between modules as stub code that every block
   could build against. Both passed an independent reviewer. Every block then started from that one
   commit.
3. **Parallel blocks.** Each block had its own leader, its own git worktree and branch, and its own
   files. Leaders surveyed with executors, spot-checked the surveys, wrote build briefs, re-ran the
   tests themselves and sent work back when the numbers did not hold. A separate test line wrote
   end-to-end tests from the usage paths alone, without reading the implementation.
4. **Second round.** When each batch finished, it merged the latest mainline back in, resolved its
   own conflicts, and went through the reviewer again, so integration would start from batches that
   were already current.
5. **Integration.** One integration leader merged the batches in a fixed order, ran the full suites,
   ran real-AI end-to-end paths with two different agent CLIs, had an executor walk through the whole
   product taking screenshots, and passed it all to an independent final reviewer.

### How merge conflicts were handled

- **Hot files had one owner.** A handful of files that every block needed (the schema, the central
  dispatcher, the prompt catalogue) were owned by the foundation leader. Other blocks did not edit
  them; they posted function-level patches on the board, and the owner applied them.
- **No shared files between blocks** otherwise; the plan assigned every file to one block.
- **The merge rule** was the same everywhere: keep what each side added; where the same spot had an
  old and a new way of doing something, keep the new one. Every merge was followed by the relevant
  tests, and conflicts the rule could not settle went to the leader, not the executor.
- Integration merged batches in the order with the fewest expected conflicts. {{TBD}} conflicting
  files needed a judgement call; the rest followed the rule.

## Lessons, and the principle each one became

### 1. A reviewer without a round limit keeps finding new ways to cheat

The test line's reviewer kept failing the end-to-end suite round after round. Early rounds found
real gaps. Later rounds were mostly about adversarial forgery: "a malicious agent could fake this
evidence file". Each fix invited a cleverer counter-example, and the test line spent {{TBD}} rounds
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
own session files into the user's real configuration folder. {{TBD}} test sessions ended up in the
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
In between: {{TBD}} questions, each one in the five cases that need the user.
At the end: a report built for this release, with the conclusion on the first screen, what the AI
decided on the user's behalf, a few things to try by hand, and where the code is.
