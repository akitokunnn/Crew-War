# Sync API: accept and serve list changes

- Dispatcher and reviewer: the sync leader; executor: Codex. Role descriptions in the repository
  that conflict with this do not apply to this task.
- Read and follow `<tasks>/shared-lists/build-rules.md` first.
- Before each step, say in a sentence or two what you are about to do and why.
- Based on: `<tasks>/shared-lists/plan.md` (core document at the top; interfaces in section 3).
  Board entries #1, #2, #3 and #5 apply to this block.

## The goal, in the user's words
See the core document, "What we are making" and the usage path "Tick an item in the shop, offline".

## Scope
1. `POST /lists/{id}/changes` accepts a batch of changes, each with a client id; a change whose client
   id was already applied is acknowledged, not applied again (board #5). (dispatcher)
2. `GET /lists/{id}/changes?since=<rev>` returns changes after `rev`. (plan section 3)
3. Last edit wins per item. (user, day 1)
4. Errors carry `code` and `detail` (board #3).
5. **Out of scope**: the app side, invite links, notifications.

## Coding requirements
<pasted from the dispatch skill, section 6>

## Tests
- Baseline first: run the API tests and list known failures.
- New: success path; the same batch sent twice (idempotent); a stale `since`; an unknown list (404);
  a malformed change (400 with code and detail); storage failure injected (500 with the real cause).
- The set of new failures must be empty.

## Delivery
`<tasks>/shared-lists/sync_delivery.md`, using the delivery template. No "should work".
