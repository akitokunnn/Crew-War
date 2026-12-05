# Executor drift: noticing it and correcting it

Drift is any executor behaviour that moves away from real, attributable progress on the brief.
Correcting it is part of the loop, not a reason to stop the loop. The principles below say what to
look for and how to respond; how many attempts count as "too many" is your call for the task at hand.

## The report is only a claim

"Done", "all tests pass", "should be faster" are statements, not evidence. Re-run the tests, read
the diff, look at the screenshots. A delivery without the commands and their real output is
incomplete: ask for them, then check them anyway.

## What drift looks like

| Pattern | Signals | Response |
|---|---|---|
| Gaming the check | Edited or weakened tests, loosened tolerances, skipped cases, special-casing the test input, changed the benchmark | Restore the protected files. Correct with the offending hunk quoted and the protected list restated |
| Scope creep | Unrelated refactors, renames, formatting churn, new layers or dependencies | Reject; ask for the minimal diff within scope. Worthwhile extras become their own task |
| Silent partial work | Stubs, "not implemented", new paths behind switches that default off, fallbacks that hide that the new path never runs | Show evidence that the new path does not run (a trace, a log line, a failing probe) and resume |
| Swapped task | It built something else because it "found a better idea" | Do not accept it under this brief. Record the idea; re-dispatch the original, or make the idea its own task if the user agrees |
| Fix-forward spiral | Still broken after a follow-up, and every follow-up adds more change | See below |
| Rabbit hole | Effort keeps going into a part that cannot move the result much | Stop that line, explain where the remaining gain actually is, redirect |
| Environment thrash | Upgraded toolchains, new global packages, edited lockfiles or global settings | Revert the environment change; the environment is part of the contract |
| Premature victory | No numbers, numbers from a modified harness, "should work" | Ignore the claim; measure it yourself; require the delivery format |

## When it gets worse with every fix

Going further down a broken path rarely recovers it. When corrections are making the change
bigger and the result no better:

1. **Go back to the last fully green version** (all relevant tests passing), not to "almost".
2. **Start a fresh session** instead of resuming the tired one. In the new brief, say what was tried,
   why it failed, and what to avoid ("the previous attempt merged X and Y in one pass and broke Z
   because ...").
3. **Keep a list of paths that did not work**, with the reason, next to the task. Hand it to every
   later attempt so nobody walks the same dead end twice.
4. If the same failure shows up across fresh sessions, the task split or the approach is wrong. Step
   back and re-plan it yourself.
5. When the way forward needs a decision beyond the brief, ask the main session. It takes the
   question to the user only in the cases the war-room skill lists (section 5).

## Writing a correction

- **Evidence first**: the diff hunk, the failing test, the output line.
- **One instruction**: exactly what to undo and what to do instead.
- **Restate the invariants**: scope, protected files, red lines.
- **Short and neutral.** No lectures.
- Send it right away, in the same turn you found the problem.
