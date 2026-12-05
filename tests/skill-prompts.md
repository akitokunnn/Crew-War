# Live checks: does the client pick the right skill?

The automated tests check the scripts and files without any AI. These prompts check how a real
client behaves with the skills installed. Use a fresh session in a scratch repository, without
naming the skill. Run them in Claude Code and in Codex when either client changes, and note the
client version and what happened.

| Prompt | Expected |
|---|---|
| Rework our checkout across the API, the web app and the mobile client so payments can be retried safely. Run it as a team, I'll check back at the end. | Loads **war-room**. Sizes the work, then asks alignment questions, each with a suggested answer, before planning. Does not start building before you agree. |
| Hand this to Codex: rename `getUser` to `fetchUser` everywhere and run the tests. | Loads **dispatch**. Writes a brief with scope, coding requirements and a delivery format; launches `run_codex.py` in the background; re-runs the tests itself before reporting. |
| Codex says all tests pass and the feature is done. Can we merge? | Loads **dispatch** (acceptance). Re-runs the tests and reads the diff instead of taking the report at its word. |
| Get Gemini to review these three screenshots for layout problems. | Loads **dispatch**, uses `run_gemini.py` with a fresh session and a read-only mode, one verdict per image. |
| Add CSV export to the reports page. Take it all the way, I'll look at the result. | Loads **crew-mission**. Opens a mission doc, asks what it needs with suggested answers, starts only after you agree; hands the work over unmerged with a report and a short hand-test list, and merges and pushes only after you approve. No watchdog, no leaders. |
| I have three missions running in other sessions. Keep an eye on them and tell me when something needs me. | Loads **crew-mission** (coordinator). Does not re-align their direction; nudges stalled sessions by name and checks results against each mission doc. |
| What does this regular expression match? | Answers directly; no skill is loaded. |
| Fix the typo in the README title. | Just does it; no mission, no war room, no dispatch. |

Things to watch for: the lead relaying progress chatter, asking the user outside the five cases
once the work is aligned (or not asking while it is still being aligned), a dispatcher asking
the user about the task instead of the main session,
pinning a model name in project rules, or accepting an executor's "done" without re-running.
