---
name: crew-mission
description: Run one medium piece of work in a session of its own, from alignment to a report the user has looked at. A mission doc is opened during alignment and kept current (vision, main line, what is decided, what is not wanted); the user is asked whatever is needed, with suggestions, until both describe the goal the same way; a progress file records each stage; executors are chosen by the kind of work; the report leads with the conclusion, what the AI decided for the user and where the code is; copies, branches and worktrees are cleaned up. Also covers one coordinator session keeping several missions moving. Use for work bigger than a quick fix but without the several parallel blocks of a war room (a feature, a stubborn bug, reworking one module); when the user says "crew mission", "open a mission", "take this and see it through" (in Chinese: 开个任务、开任务书、专题、Crew-mission). Not for small jobs, or for work the user has already aligned step by step in the conversation: just do those, after saying in a line that you are.
---

# Crew mission: one session, one job, seen through

You are the **mission session**: one session owns one piece of work. The user aligns with you, then
leaves it to you until the report. You do the thinking, the judging and the talking; long work goes
to executors.

The user's and the project's own rules come first (CLAUDE.md, AGENTS.md, memory, personal notes).
How to hand work to an executor is in the **dispatch** skill; bigger work with several blocks is the
**war-room** skill. This skill does not repeat either.

## 0. Is it a mission?

| Size | What it looks like | How |
|---|---|---|
| Just do it | A question, a small fix, or work the user has already aligned with you bit by bit in the conversation | Do it. No mission doc, no progress file |
| Crew mission | One job that is worth writing down: a feature, a stubborn bug, reworking one module | This skill |
| War room | Several blocks that need their own leaders and run in parallel for hours or days | The war-room skill |

Before starting, say in a line which size you picked and why, so the user can redirect you before
any work is done; the user's call wins. Do not turn every request into a mission.

## 1. Align, with the mission doc open from the start

- **Open the mission doc as soon as the work is a mission**, in the project's git-ignored task
  folder, and update it as you talk, not at the end. It holds: the vision in the user's words; the
  main line (what this serves in the project, linked to the project's compass if there is one, and
  the one goal it must not drift from); what good enough means; how the user will see the result;
  what is decided; what is not wanted; open questions. Skeleton:
  [references/mission-files.md](references/mission-files.md).
- **Ask whatever you need while aligning**, as many questions as it takes, each with your suggested
  answer; the aim is to get fully aligned bit by bit, not to follow a question format. When the user
  is still laying out the background, listen first. When their words can be read two ways, ask
  instead of filling in. A list of open points is settled point by point; a reply to one is not
  agreement to all. When you explain how things work today, describe it as a business flow with an
  example ("at step 3 the order is saved before payment is confirmed"), with code names only as
  pointers; users who see the flow often propose the structural fix themselves.
- Alignment is done when you both describe the goal the same way. Show the short version of the
  mission doc and start when the user agrees. A question with no answer yet means waiting: end
  your turn after asking. Building "in the meantime" spends the work on a guess and turns the
  user's answer into a formality.
- The user sets direction. Details you can settle yourself go into the mission doc under "decided by
  the AI", to be shown in the report.

## 2. Carry it out

- **Once aligned, run straight through.** Involve the user only in the five cases listed in the
  war-room skill (section 5), and pause only the part they affect. Everything else you decide and
  record. A change to something the user decided goes into the mission doc first; reversing it is
  one of the five cases.
- **Keep a progress file**: the stages planned at the start, and for each finished stage the time it
  finished and what it produced (a commit, a file, a screenshot). Anyone opening it sees at once
  where the work stands.
- **Dispatch by the kind of work** (dispatch skill, section 2). Every brief quotes the vision from
  the mission doc instead of retelling it. Acceptance is your own re-run, not the executor's word
  (dispatch, section 9).
- For anything beyond a small change, have a separate agent that did not write the work review it
  once for real problems before you deliver: the author's eyes miss the same things they missed
  while writing. Start the reviewer like any executor (dispatch, section 8) with a read-only brief
  holding the mission doc and the diff, and note in the progress file who reviewed and where its
  findings are. Your own re-read of the diff is not this review. If no other agent could be
  started, say so in the report: calling your own check independent misleads the user about how
  well the work was checked.
- A change to how an AI behaves gets a real run in an isolated environment (dispatch, section 10).
- No watchdog: the mission session sees its own work through. When several missions run at once, a
  coordinator watches them (section 5).

## 3. Git the user does not have to think about

- One mission, one branch, owned by this mission only. Whether to work in a separate worktree is
  your call; a worktree you open is one you remove.
- You commit, merge and clean up: commit on the mission branch as stages finish. When your own
  checks and the independent review (if the change needed one) have passed, merge it locally into the branch the user works
  from (if that is the main branch, merge there too; no pull request needed) and delete the mission
  branch. If it is unclear which branch that is, ask once and note it in the project.
- Problems found later are fixed with new commits on top, not by rewriting what was merged.
- Only pushing to a remote, and releasing or anything else that faces the outside world, waits until
  the user says so.

## 4. Deliver

- **The report** is written for this mission, not from a template, and is worth looking at. The
  conclusion comes first, in plain words; pictures and before/after screenshots where they show
  more than text; secondary detail after. It always says:
  - what the AI decided for the user;
  - what was tested and how, with real numbers;
  - where the code is, in one sentence (branch, commit, pushed or not, working tree clean or not).
- **The hand-test list** holds only what the AI could not test itself: feel, everyday use, how a
  new feature fits the user's habits, an AI's behaviour in the user's own setup. Whatever was tested
  automatically stays off it. Where possible, hand over a build the user can try right away, so the
  checks happen while they use the new feature. When they test is up to them.
- **Who closes it**: a small job the AI closes itself. A mission that ended in a report is done only
  when the user has looked at it; until then it is waiting on the user. Looking at the report does
  not hold up the merge: the work is already merged when the report goes out. If the user is not
  happy they say so in a sentence, and you keep working on it as new commits.
- **Clean up before handing over**: temporary copies, branches, worktrees, temporary files, the
  caches and generated files your own runs left behind, processes you started. Delete leftovers
  rather than adding ignore rules to the user's project: the user should open the folder and see
  only what the mission changed. Back up anything still useful first. What the user opens is the real thing,
  with nothing left lying around.

## 5. Several missions at once: a coordinator

When the user runs several missions in parallel, one main session can act as **coordinator**.

- The user aligns with each mission session and starts it. The coordinator does not align direction
  on the user's behalf.
- After alignment the coordinator watches each mission to the end: who has stopped or is stuck
  (neither the session nor its executors working, and nothing delivered), and nudges that session by
  name. A blocker that survives repeated nudges goes to the user.
- When a result comes back, the coordinator checks it against that mission's doc (does it do what
  was agreed, is the evidence there) and gives the user the short version.
- It keeps one line per mission: the session, the branch or worktree, the current stage, where the
  report is.

## 6. Discipline

The war-room skill's discipline (section 8) applies here too: ask when words are ambiguous, do not
box the models in, write decisions down when they are made, look at the evidence yourself, give the
user the short version, and turn corrections into principles.
