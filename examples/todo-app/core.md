# Shared lists: core document

## What we are making
> "I want to share my groceries list with my partner. We both add things, and when one of us
> ticks something off in the shop, the other sees it right away. No accounts drama."
> (the user, day 1)

## Good enough means
- Two people on two phones see each other's changes within a couple of seconds on a normal connection.
- Nothing typed offline is lost; it syncs when the phone is back online.
- Sharing takes one link, no sign-up for the person invited.

## Real usage and constraints for this batch
- Lists are small (under 200 items) and shared by 2-5 people.
- Phones go offline in shops; this is the normal case, not an edge case.
- Existing single-user lists must keep working unchanged.

## How you will see it at the end
A short screen recording of two phones side by side: add on one, tick on the other, airplane mode
on and off, both converge. Plus three things to try yourself.

## Decided by you / not wanted
- Decided: last edit wins per item; no merge dialog. (day 1)
- Not wanted: chat, comments, push notifications in this batch.

## Usage paths

### Share a list
Where you click: "Share" on a list -> what you see: a link and a "copy" button -> what the AI built:
a share token stored with the list, an invite page -> how you know it is finished: your partner opens
the link and sees the list with your name on it.

### Tick an item in the shop, offline
Tick -> the item greys out at once, a small "waiting to sync" dot appears -> the change is queued
locally -> back online, the dot disappears and the other phone shows the tick.

### First use / empty state
Opening a shared link with no items shows "Nothing here yet. Add the first thing."

## What the AI decided for you
- Sync uses the existing HTTP API with polling every 2 s while the list is open, not a new socket
  service (simpler to run; good enough for 2-5 people).
- Invite links expire after 7 days.

## Acceptance
| Requirement | Check |
|---|---|
| Changes visible within seconds | Two-client end-to-end test: change on A, assert on B within 3 s |
| Nothing lost offline | Test: queue 20 edits offline, reconnect, all 20 arrive exactly once |
| Single-user lists unchanged | Existing test suite passes unchanged |
