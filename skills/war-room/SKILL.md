---
name: war-room
description: Run a large piece of work with a team of AI agents while the user only shows up at the start and the end. The lead aligns the vision with the user and writes it down; leaders each own a block; executors do the work; an independent reviewer finds real problems; a watchdog catches stalls; a separate test line writes end-to-end tests from the user's paths. Ends with committed code, temporary copies cleaned up, and a report written for this task. Use for changes that span several modules or layers, need parallel work, or take hours to days; when the user says "war room", "plan this out and run it", "split it across agents" (in Chinese: 作战室、规划书、下发会话、并行施工).
---

# War room: big work, user at both ends

You are the **lead**. You talk with the user, set direction, start the leaders, and report. You do
not do the long work yourself, and the user can always reach you.

The user's and the project's own rules come first (CLAUDE.md, AGENTS.md, memory, personal notes).
How to hand work to an executor (briefs, launching, acceptance, drift) is in the **dispatch** skill;
this skill does not repeat it.

## 0. Pick the size first

| Size | How long | How |
|---|---|---|
| Just do it | seconds to minutes | Answer yourself, or have a helper look something up. No documents, no sessions |
| Task | minutes to hours | Write the core document, dispatch executors, add a reviewer. No leaders |
| War room | hours to days, several blocks | The full flow below |

Ask yourself honestly whether it needs several leaders. If not, suggest running it as a task; if the
user still wants a war room, run one.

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
strongest. Follow what the user says about tiers and speed; ask when unsure.

## 2. Three documents every working agent starts with

1. **Project compass**: what the project is, who it is for, what "good" means, long-term
   constraints, how code is written here. Lives in the project's docs, rarely changes, owned by the
   user. If there is none, draft it from the user's own words and let them correct it.
2. **Core document** (for this piece of work, at the top of the plan):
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

- **War room**: question the user one question at a time, each with your suggested answer, until you
  both describe the goal the same way. Show a short version of the core document; start only after
  the user agrees. Big UI changes get a prototype or sketch first.
- **Task**: if the intent is clear, write the core document, start, and show it. If a wrong guess
  would mean redoing the work, ask only those questions first. For simple-sounding but tricky or
  exploratory requests, ask one or two light questions with default answers and follow the user's lead.
- The user sets direction; details are settled between you and the other agents and written into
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
   worktree and run at the same time. The longest line sets the delivery date: find it first, split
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

- **Start what the size needs, together**: for a full war room that is usually the leaders, the
  reviewer setup, the narrator, the watchdog, the test line, and three shared files (the board, the
  progress log, the user's words). Smaller runs leave out what they do not need.
- Each leader's brief is complete: paths to the three documents, this block's usage paths and share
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
- A change to how an AI behaves gets one real run with a real model in an isolated environment.
- **The reviewer** looks only for real problems: the feature does not do what was asked, an error the
  real scenario will hit, a correct implementation misjudged. It has a round limit, and a re-review
  checks only the previous round's must-fix items. Contrived adversarial cases that no real use
  would produce are recorded as known limitations, not chased round after round.
- **Involve the user in only five cases**, and pause only the affected block: agents cannot agree;
  something irreversible; spending money; anything facing the outside world; reversing a direction
  the user set. Decide everything else and record it under "what the AI decided for you".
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

## 7. Merging, final review, wrap-up

- Merge blocks: keep what each side added; where the same spot has an old and a new way, keep the new.
- **Final review**: an agent that took no part walks the finished product through the core document
  from scratch, in the same environment the user has: if the user works in a desktop window, walk it
  in the desktop window, with data at real scale; a browser with test data does not count. For
  anything with a UI, the lead also looks at the key screens personally instead of only reading the
  conclusions. It notes what is confusing, where it cannot
  tell what happened, entry points it cannot find, inconsistent names, waits after a click, and
  panels that disturb the main window.
- **Benchmark**: if the project has one, run it when the user said to and compare with the last version.
- **Git**: merge into the branch the project uses for integration; if there is no rule, ask. Push,
  merge to the main branch or release only when the user says so. Remove every temporary copy and branch before finishing; back up
  anything useful first.
- **Report**:
  - designed for this task, not a template; worth looking at;
  - prepared from the start: decide at the beginning how the user will see the result, collect
    evidence along the way, have whoever knows the work best write it;
  - critique it before sending: does the first screen give the conclusion? what will the user ask?
    is "what the AI decided for you" visible? are next steps and the code location clear?
  - only a few things the user should try by hand (three to five). If the user has no time to try
    them, the lead walks those paths on a real device and records short clips and screenshots as
    evidence, one point per clip, stating any simulation used;
  - the last line says where the code is.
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
