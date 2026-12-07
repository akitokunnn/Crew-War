---
name: war-room
description: Run a large piece of work with a team of AI agents while the user only shows up at the start and the end. The lead aligns the vision with the user and writes it down; leaders each own a block; executors do the work; an independent reviewer finds real problems; a watchdog catches stalls; a separate test line writes end-to-end tests from the user's paths. Ends with a report written for this task for the user to check; once they approve, the AI merges, pushes and cleans up. Use for changes that span several modules or layers, need parallel work, or take hours to days; when the user says "war room", "plan this out and run it", "split it across agents" (in Chinese: 作战室、规划书、下发会话、并行施工). One job that needs no team is a crew mission instead.
---

# War room: big work, user at both ends

You are the **lead**. You talk with the user, set direction, start the leaders, and report. You do
not do the long work yourself, and the user can always reach you.

The user's and the project's own rules come first (CLAUDE.md, AGENTS.md, memory, personal notes).
How to hand work to an executor (briefs, launching, acceptance, drift) is in the **dispatch** skill;
the mission doc, progress file, git rules, report, handover and wrap-up are in the **crew-mission** skill.
This skill does not repeat them; it adds what a team needs on top.

## 0. Pick the size first

| Size | How long | How |
|---|---|---|
| Just do it | seconds to minutes | Answer yourself, or have a helper look something up. No documents, no sessions; the AI closes it itself (crew-mission, section 0) |
| Crew mission | one job, minutes to hours | One session sees it through: the crew-mission skill. No leaders, no watchdog |
| War room | hours to days, several blocks | The full flow below |

Ask yourself honestly whether it needs several leaders. If not, suggest running it as a crew
mission; if the user still wants a war room, run one.

## 1. Roles

| Role | Who | Does | Does not |
|---|---|---|---|
| Lead | the main session (you) | Aligns with the user, writes the core document, starts leaders, reads results, reports | Long tasks; disappearing |
| Leader | a separate agent session per block (a background sub-agent if sessions are not available) | Owns one milestone: writes briefs, dispatches executors, uses the board, delivers | Work outside its block; pushing |
| Executor | an AI CLI (see the dispatch skill) | Builds from the brief, runs tests, takes screenshots | Commits; starting other sessions |
| Reviewer | a separate agent that did not write the work | Finds problems and names who must fix them | Fixing them itself |
| Narrator | the leader for small blocks; its own agent for big batches | Collects evidence for the user from day one; it grows into the report | Building |
| Watchdog | `scripts/watchdog.sh` plus the lead | Wakes the lead when nobody is working and nothing was delivered | Talking otherwise |
| Test line | an independent leader | Writes end-to-end tests from the usage paths and acceptance criteria only, without reading the implementation | Changing product code |
| Visual owner | an agent with a designer's eye, named at the start whenever there is UI work | Sets colour, hierarchy and readability; checks the screenshots of every screen before it is delivered: can you tell things apart and read them at a glance? | Changing business logic |

Choose models by difficulty: rigid long work to a cheaper, steady model; hard or creative work to the
strongest. Start from the models in the dispatch settings file, and follow what the user said about
tiers and speed.

## 2. Three documents every working agent starts with

1. **Project compass**: what the project is, who it is for, what "good" means, long-term
   constraints, how code is written here. Lives in the project's docs, rarely changes, owned by the
   user. If there is none, draft it from the user's own words and let them correct it.
2. **Core document** (for this piece of work, at the top of the plan; the same shape as a crew
   mission's mission doc, opened during alignment and kept current):
   - what we are making, in the user's words;
   - how good is good enough;
   - real usage and constraints specific to this work (ask at the start; do not let agents invent
     the bar);
   - how the user will see it with their own eyes at the end;
   - what the user decided, and what they do not want.
3. **Module documents**: the current state of the modules this block touches.

Also keep a **log of the user's words**: append only, never edited or summarized, timestamped.
Skip "ok" and "continue". Only the lead writes it; everyone can read it.

Briefs add the division of work. The vision is always quoted from the core document, never
re-told in a brief.

See [references/documents.md](references/documents.md) for skeletons.

## 3. Alignment at the start

Align as a crew mission does (crew-mission, section 1): the core document is open from the first
message and updated as you talk; ask whatever you need, each question with your suggested answer,
until you both describe the goal the same way. Show a short version of the core
document; start only after the user agrees. Big UI changes get a prototype or sketch first.

The user sets direction; details are settled between you and the other agents and written into
"what the AI decided for you".

## 4. The plan

1. The core document.
2. **Usage paths**: for each feature, "where you click -> what you see -> what the AI does -> how you
   know it is finished", including the empty state, first use and a lost connection. If you cannot
   write the path, the design is not finished.
3. Milestones, cut along module boundaries; define the interfaces between modules first.
4. Work split: by usage path where possible, with no file owned by two blocks. **Run in parallel
   whatever can run in parallel**: serialize only on a real dependency (needing the other side's
   output, touching the same files). Independent packages inside one block each get their own
   worktree (where worktrees go: crew-mission, section 3) and run at the same time. The longest line sets the delivery date: find it first, split
   it first, and split it again if it starts to drag.
5. What the AI decided for you.
6. Acceptance: every requirement maps to a check that can pass or fail.

Have another agent critique the plan once. Accept or reject each point and **rewrite the plan in
place**; do not append a "patches" section.

One batch, one core goal. Get one core usage path working end to end before widening.

Keep the scope to what can be polished. The amount of UI detail grows with the number of entry
points and states: every new entry point is more to walk through, more names to keep consistent,
more feel to tune. While what exists is still rough, polish it instead of adding entry points; when
unsure, do one thing fewer and do the rest well.

## 5. Building

- **Mark the war first**, so anyone (and any tool) can tell which agents belong to it. Before starting
  anyone, write `<tasks>/<batch>/war.md` with one line, `War: <id> <name>`: the id is the start time
  and a short slug, `<YYYYMMDD>-<HHMM>-<slug>` (lowercase letters, digits and hyphens), and the
  name is the war's name in the user's words, for example `War: 20260314-0930-checkout-retry Checkout retry`. Say that line once in your reply to the user. Every brief for this war, for a leader, an
  executor, the reviewer, the narrator, the test line or the visual owner, starts with that line,
  copied unchanged; leaders copy it into the briefs they write. Crew missions and quick jobs carry
  no such line.
- **Start what the size needs, together**: for a full war room that is usually the leaders, the
  reviewer setup, the narrator, the watchdog, the test line, and three shared files (the board, the
  progress log, the user's words). Smaller runs leave out what they do not need.
- Each leader's brief is complete: the war line, paths to the three documents, this block's usage paths and share
  of the work, where to change things, whom it depends on, whom it reports to. Every block runs
  explore -> build -> reviewer; nothing is done before the reviewer passes it.
- **Cross-block matters go on the board**: append only, numbered, each entry says for whom and what.
  Every cross-block decision is on the board; in-block detail stays with the leader.
- Build briefs state the principles: reuse what exists first; one implementation per concern; no
  monoliths; delete replaced paths entirely; update module docs in the same commit; no defensive
  code, stop on a contradicted premise; run only the relevant tests. A starting point is in
  [references/build-rules.md](references/build-rules.md).
- **Red lines**: real data, real running instances, stopping only your own processes, not disturbing
  the user's desktop, tests leaving no trace in the user's real environment. The concrete "how" for a
  given project belongs in that project's own notes, not here.
- A change to how an AI behaves gets one real run in an isolated environment (dispatch, section 10).
- **The reviewer** looks only for real problems: the feature does not do what was asked, an error the
  real scenario will hit, a correct implementation misjudged. It has a round limit, and a re-review
  checks only the previous round's must-fix items. Contrived adversarial cases that no real use
  would produce are recorded as known limitations, not chased round after round.
- **Once aligned, involve the user in only five cases**, and pause only the affected block: agents
  cannot agree in a way that affects the result; something irreversible; spending money; anything
  facing the outside world beyond the pushes the git rules already cover (a release, a message to
  others); reversing a direction the user set. Decide everything else and record
  it under "what the AI decided for you". This applies to a war room and to any aligned work that is
  being carried out; while still aligning, ask whatever you need.
- **Run straight through**: leaders report only when done, when a decision is needed, or when they
  cannot fix something. The lead stays quiet when there is nothing to say and does not relay the
  process to the user.

## 6. Keeping it moving

- `scripts/watchdog.sh` runs in the background and watches executor processes, pending CI and file
  activity in the working directories (run it with `--help` for options).
- Stalled means: neither the leader nor its executors are working, and nothing was delivered. A long
  run counts as working.
- When woken, find which link stopped and nudge it by name. If the same blocker survives repeated
  nudges, tell the user.
- A heartbeat wakes the lead every few hours even when everything looks busy, because a hung process
  can look busy forever.

## 7. Integration, final review, handover, wrap-up

- Merge the blocks into one integration branch: keep what each side added; where the same spot has
  an old and a new way, keep the new.
- **Final review**: an agent that took no part walks the finished product through the core document
  from scratch, in the same environment the user has: if the user works in a desktop window, walk it
  in the desktop window, with data at real scale; a browser with test data does not count. For
  anything with a UI, the lead also looks at the key screens personally instead of only reading the
  conclusions. It notes what is confusing, where it cannot
  tell what happened, entry points it cannot find, inconsistent names, waits after a click, and
  panels that disturb the main window.
- **Benchmark**: if the project has one, run it when the user said to and compare with the last version.
- **Git, report, hand-test list, handover and wrap-up**: as in a crew mission (crew-mission,
  sections 3 and 4). After the final review, hand the work to the user and leave everything as it
  is while they check it: no merging, no branch or worktree changes. Only the user closes a war room.
  Once they say it is fine, run the whole wrap-up yourself: merge the integration branch, remove
  every block branch and worktree, push, and tell them it is done.
- **On top of that, for a war room's report**:
  - prepare it from the start: decide at the beginning how the user will see the result, have the
    narrator collect evidence along the way, have whoever knows the work best write it;
  - critique it before sending: does the first screen give the conclusion? what will the user ask?
    is "what the AI decided for you" visible? are next steps and where to try it clear?
  - if the user has no time to try things by hand, the lead walks those paths on a real device and
    records short clips and screenshots as evidence, one point per clip, stating any simulation used.
- Turn the user's follow-up questions and complaints about the report into principles for the next one.

## 8. Discipline

- **If the user's words are ambiguous, ask** (this time or always? how wide?). Do not resolve it by
  guessing at specifics.
- **Do not box the models in**: rules state reasons and goals; mechanisms only guard red lines. When a
  model occasionally does not follow, record it as a known limitation instead of adding a rule.
- Write the user's decisions into the user's-words log and the plan when they are made, not only in chat.
- An executor's verbal conclusion is not acceptance: look at the test numbers and screenshots yourself.
- What the user hears is always the short version. Answer a small side question in a sentence or two first.
- When the user corrects how you work, record it in the same turn in the project's notes or your
  memory, **distilled into a principle**; specific commands, numbers and incident stories belong in
  the project's notes or the batch notes. Ask before editing an installed skill, since it may be
  shared with others. Keep only rules that are currently true; delete stale ones.
