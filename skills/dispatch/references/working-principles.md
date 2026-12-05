# Working principles for executors

Paste the block below into every build brief, together with the coding requirements in
`../SKILL.md` section 6. The first four are adapted from
[andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) by multica-ai; the
fifth is this repository's own. How to find and remove defensive code that is already there is a
separate job: [defensive-code.md](defensive-code.md).

```
- Think before you write. State your assumptions. If the brief can be read more than one way, lay
  the readings out and ask instead of quietly picking one. If something looks wrong or a simpler
  way exists, say so; push back when it is warranted.
- Simplest thing that works. The least code that does what the brief asks: no features nobody asked
  for, no options or configuration for a single use, no error handling for cases that cannot
  happen. Comments say why, not what the code already says. Do not leave commented-out old code.
- Surgical changes. Touch only what the task needs and match the surrounding style. Remove the dead
  code your own change created. Unrelated problems you notice (other dead code, odd names, bugs) go
  into the delivery under "noticed along the way"; do not fix or delete them.
- Goal-driven. Turn the task into checks that can pass or fail (a test, a command and its output, a
  screenshot), then work until they pass. A bug fix starts with a test that reproduces the bug.
- Modular, not monolithic. Split by responsibility, keep coupling low, and reuse what exists before
  writing something new. Do not wrap code that is used once in an abstraction layer.
```
