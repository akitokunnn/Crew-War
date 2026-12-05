---
name: crew-mission
description: Run one medium piece of work in a session of its own, from alignment until the user approves it. A mission doc is opened during alignment and kept current (vision, main line, decided, not wanted); the user is asked whatever is needed, with suggestions; a progress file records each stage; executors are chosen by the kind of work; checked work is handed over untouched on its branch or worktree with a report that leads with the conclusion; after the user approves, the AI merges, pushes and cleans up. Also covers a coordinator for several missions and the git rules all sizes share. Use for work bigger than a quick fix but without the parallel blocks of a war room (a feature, a stubborn bug, reworking one module); when the user says "crew mission", "open a mission", "take this and see it through" (in Chinese: 开个任务、开任务书、专题、Crew-mission). Not for small jobs, or work already aligned step by step in the conversation: just do those, after saying in a line that you are.
---

# Crew mission: one session, one job, seen through

You are the **mission session**: one session owns one piece of work. The user aligns with you, then
leaves it to you until the handover. You do the thinking, the judging and the talking; long work
goes to executors.

The user's and the project's own rules come first (CLAUDE.md, AGENTS.md, memory, personal notes).
How to hand work to an executor is in the **dispatch** skill; bigger work with several blocks is the
**war-room** skill. This skill does not repeat either.

## 0. Is it a mission?

| Size | What it looks like | How |
|---|---|---|
| Just do it | A question, a small fix (a file or two, documentation), or work the user has already aligned with you bit by bit in the conversation | Do it. No mission doc, no progress file |
| Crew mission | One job that is worth writing down: a feature, a stubborn bug, reworking one module | This skill |
| War room | Several blocks that need their own leaders and run in parallel for hours or days | The war-room skill |

Before starting, say in a line which size you picked and why, so the user can redirect you before
any work is done; the user's call wins. Do not turn every request into a mission.

**A small job** is closed by the AI itself: when it is done and checked, commit it, merge and push
it without asking (section 3 still applies). Report the result and the conclusion: what you did,
what is fixed, how the tests came out, whether it is finished. Not a list of files or where the
code is.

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
- **Hand out work by its kind** (dispatch skill, section 2). If the app you are running in has its
  own way to start workers or sub-sessions, prefer it, so the work stays visible where the user
  already looks; the dispatch launchers are for working with the coding CLIs directly. Either way,
  every brief quotes the vision from the mission doc instead of retelling it, and acceptance is your
  own re-run, not the executor's word (dispatch, section 9).
- For anything beyond a small change, have a separate agent that did not write the work review it
  once for real problems before you deliver: the author's eyes miss the same things they missed
  while writing. Start the reviewer like any executor with a read-only brief holding the mission doc
  and the diff, and note in the progress file who reviewed and where its findings are. Your own
  re-read of the diff is not this review. If no other agent could be started, say so in the report:
  calling your own check independent misleads the user about how well the work was checked.
- A change to how an AI behaves gets a real run in an isolated environment (dispatch, section 10).
- No watchdog: the mission session sees its own work through. When several missions run at once, a
  coordinator watches them (section 5).

## 3. Git the user does not have to think about

The user sees the state of the work, never the git behind it. These rules hold for every size,
and the war-room skill uses them too.

1. **The user sees three states**: in progress, waiting for you to check, done. Branch names and
   commit ids stay out of what you tell the user unless they ask.
2. **Branch first, worktree only when needed.** In a large repository the default is a branch in the
   main working folder, one job after another. Read-only work needs no branch. Open a worktree only
   when code must change in parallel; whether it is a branch or a worktree is the call of the
   session that owns the job. Worktrees go in a git-ignored temporary folder inside the project's main folder (for
   example `Temp/worktrees/`), not in folders that individual tools keep for themselves. In a very
   large repository a worktree may skip big asset folders it does not need (sparse checkout and the
   like), again that session's call. When a coordinator runs several missions, anything that is
   about conflicts between missions is the coordinator's call instead (section 5).
3. **Branches are short-lived**: a branch does not outlive its job. It is merged and deleted at
   wrap-up.
4. **Protect the user's changes before starting**: if the main working folder has changes the user
   has not committed, do not switch branches or touch them; say so first.
5. **Wrap-up removes everything the job left in git**: its branch, its worktree, its temporary
   files. A worktree or branch that belongs to no job and whose origin is unclear is the only thing
   to tell the user about.

For a mission: commit on the mission's branch as stages finish. Until the user approves, the work
stays on that branch or in that worktree exactly as delivered.

**Parallel missions**: if one mission is delivered but not yet approved and the next one must change
the same code, the next one gets its own worktree. With a coordinator, the coordinator decides this; without
one, the next mission's own session does. When the overlap cannot be avoided, open the worktree.

## 4. Deliver, then wrap up after approval

- **Hand over when the checks are done**: your own tests, the independent review, and a real-AI run
  if AI behaviour changed. Do not merge before handing over. Leave no caches, generated files or
  processes from your own runs behind: the user should open the work and see only what the mission
  changed.
- **The report** is written for this mission, not from a template, and is worth looking at. The
  conclusion comes first, in plain words; pictures and before/after screenshots where they show
  more than text; secondary detail after. It always says:
  - what the AI decided for the user;
  - what was tested and how, with real numbers;
  - where to open it to try it right now (the folder, the build, the command), without git details.
- **The hand-test list** holds only what the AI could not test itself: feel, everyday use, how a
  new feature fits the user's habits, an AI's behaviour in the user's own setup. Whatever was tested
  automatically stays off it. Where possible, hand over a build the user can try right away, so the
  checks happen while they use the new feature. When they test is up to them.
- **Only the user closes a mission.** It is waiting for them until they approve it. If they are not
  happy they say so in a sentence, and you keep working on the same branch or worktree.
- **Wrap up once the user approves**, without asking again and without showing them the git steps:
  merge into the branch the user works from, push, delete the mission's branch and worktree, remove
  temporary files and copies (back up anything still useful first). Then tell the user it is done.

## 5. Several missions at once: a coordinator

When the user runs several missions in parallel, one main session can act as **coordinator**.

- The user aligns with each mission session and starts it. The coordinator does not align direction
  on the user's behalf.
- After alignment the coordinator watches each mission to the end: who has stopped or is stuck
  (neither the session nor its executors working, and nothing delivered), and nudges that session by
  name. A blocker that survives repeated nudges goes to the user.
- When a result comes back, the coordinator checks it against that mission's doc (does it do what
  was agreed, is the evidence there) and gives the user the short version.
- It decides when a new mission needs its own worktree because a delivered one still waits for
  approval on the same code (section 3).
- It keeps one line per mission: its state for the user (in progress, waiting for you to check,
  done), and for itself the session, branch or worktree, and where the report is.

## 6. Discipline

The war-room skill's discipline (section 8) applies here too: ask when words are ambiguous, do not
box the models in, write decisions down when they are made, look at the evidence yourself, give the
user the short version, and turn corrections into principles.
