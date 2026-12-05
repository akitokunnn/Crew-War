# Mission files

Both live in the project's git-ignored task folder, for example `<tasks>/<mission>/`. They are
starting points: keep what the mission needs and drop the rest. A war room's core document and
progress log use the same shapes (see the war-room skill's `references/documents.md`).

## Mission doc (`<tasks>/<mission>/mission.md`)

Opened during alignment and updated as you talk.

```markdown
# <Mission>

## Vision
> <the user's words, quoted, with the date>

## Main line
<what this serves in the project (link the compass if there is one); the one goal this mission
must not drift from>

## Good enough means
## Real usage and constraints
## How you will see it at the end
<the report, a build to try, screenshots, a recording>

## Decided
- by you: <decision> (<date>)
- by the AI: <decision>, because <reason>

## Not wanted
## Open questions
<removed one by one as they are answered; empty once aligned>
```

## Progress file (`<tasks>/<mission>/progress.md`)

```markdown
| Stage | Finished | Output |
|---|---|---|
| Survey of the sync code | <date time> | `<tasks>/<mission>/survey_last.md` |
| Build | <date time> | commit `<hash>` on `<branch>` |
| Review | | |
| Report | | |
| Wrap-up (after the user approves) | | |
```

Plan the stages at the start; fill in a row when a stage finishes. Add a stage when the work turns
out to need one.
