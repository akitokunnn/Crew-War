# Build rules (starting point)

A leader copies this into the batch folder, fills in the `<...>` parts and adds the project's own
pitfalls at the end. Every build brief then starts with "Read and follow `<path>/build-rules.md`".
The coding requirements and error-handling principles themselves are in the dispatch skill; paste
them in rather than rewriting them.

---

- Dispatcher and reviewer: <leader>; executor: <executor>. Role descriptions in the repository that
  conflict with this do not apply.
- Source of truth: the plan `<path>`; its text wins (critique results were folded into it).
- Background material (surveys, root causes, reviews) is in `<tasks>/`. Line numbers there are
  starting points; re-check before editing.
- Before each step, say in a sentence or two what you are about to do and why.

## How to build

- Look for something to reuse before writing new code.
- One implementation per concern; no second copy "for this case".
- No monoliths: split by responsibility, follow the existing module boundaries.
- When a new path replaces an old one, delete the old one entirely and list what you deleted.
- Update the module's documentation in the same change.
- Coding requirements and error-handling principles: <pasted from the dispatch skill>.
- Data models, storage formats, protocols and module boundaries change only as the plan's frozen
  interfaces say; anything beyond that, stop and report.
- User-facing text is short and plain, without internal names. Each concept's display text (states,
  buttons, levels, model names) is defined in one place, so every screen calls it the same thing.
- A click responds at once: a change that only affects the page does not wait on the backend; a
  multi-step flow (onboarding, wizards, multi-field forms) keeps choices in the page and saves once
  at the last step. Where waiting is unavoidable, say what the user sees while waiting.

## Red lines

- No commit or push; the leader commits.
- Real data and real running instances are off limits: <this project's real data and processes>.
- Stop only processes you started, by their recorded ids. Never stop processes by name or pattern.
- Do not disturb the user's desktop: windows stay hidden or off-screen and do not take focus, errors
  do not pop dialogs, everything you start is closed when you finish.
- Tests leave no trace in the user's real environment: temporary homes and config folders, copied
  credentials deleted afterwards.
- No new dependencies.

## Tests

- Run only the tests related to the change. The full suite runs when the project's rules say so.
- New tests cover the success path, injected failures, idempotency and edges.
- Keep paths, shortcuts and separators portable across the operating systems the project supports.
- Review-only tasks read the source; bugs go into the delivery, not into a quiet fix.

## Delivery

Write `<tasks>/<block>_delivery.md`:

- each scope item: done or not, and why;
- files changed; what was deleted;
- where it departs from the plan;
- test commands with real pass and fail counts;
- what can only be verified together with another block;
- risks;
- real-AI run, if AI behaviour changed: model used, what the AI actually did, where it differed.

No "should work".

## Project pitfalls

<append the ones that apply to this block>
