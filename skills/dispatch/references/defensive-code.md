# Cleaning up defensive code: survey, classify, build

Use this when a codebase has accumulated broad catches and silent fallbacks, and you want errors to
surface with their real cause (see the error-handling principles in `../SKILL.md`).

## 1. Survey (read-only)

Dispatch a read brief. One row per broad catch or silent fallback: location (`file:line` plus a line
of original text), what happens today on error, which failures it hides, the class, the reason, the
suggestion. Only three classes are allowed:

- **R (remove)**: swallows the error and returns empty or a default, or only reports a fixed code
  -> report the real error, or convert it once at the outermost layer into an error that carries the
  real message.
- **N (narrow)**: letting it through is justified by the design, but the catch is too wide
  -> narrow it to the specific error type and record type plus message.
- **K (keep)**: justified, already narrow, already recorded.

**N and K must cite where the design says so** (a document section or the user's own words). Without
a citation it leans to R; nobody guesses the original author's intent, and the main session makes the
final call on each item from what was aligned with the user. The exception is a check that the
project's stack notes list as "there for correctness" (see section 4): that is K, with the category
named, even without a document.

The main session then decides, item by item. The build brief lists the items by number and the delivery
reports each one as changed or not changed, with the reason.

## 2. Second pass: inefficiency caused by caution

Only about cost. Things done "just in case": re-reading the same file or config, repeated queries
and N+1 patterns, copying or serializing large objects back and forth, validation repeated at every
layer, extra health probes and retries on empty results, a process calling itself over HTTP,
computing both the old and the new way and keeping one.

Each finding states: location, what happens, the cost per run (count and magnitude), what it guards
against, whether something else already guarantees that, and a suggestion (remove / cache with a
stated invalidation rule / merge / keep with a reason). List "looks redundant but keep" separately.
**Checks with a correctness purpose (re-checking under a lock, permission and tenant boundaries,
validating external input) are never removed as redundant.**

## 3. Reading a diff for defensive code

Search the diff, not only the files you expected to change. Typical shapes, whatever the language:

- catch-all handlers (`catch (e)`, `except Exception`, bare `except`, `rescue => e`) that continue;
- a catch followed directly by returning null, an empty list or a default;
- lookups with a default for keys that must exist;
- reflection-style "does it have this attribute?" checks on objects whose shape is known;
- new feature flags, `*_ENABLED` switches or environment-variable overrides;
- early returns on null where null should be impossible;
- anything named fallback, legacy or compat.

## 4. Stack notes

Keep a short note per stack in the project (not in this skill) with three lists:

1. **How defensive code looks here**: the patterns above in this language's idioms.
2. **Checks that are there for correctness** and must not be classified R: for example lifetime and
   validity checks on engine-managed objects, re-checks under a lock, permission and tenancy
   boundaries, validation of responses from external services.
3. **Environment traps that produce false failures**: for example row-level security making a query
   silently return zero rows, test directories that fail when run together, path exclusions that
   accidentally hide real code.

Example for a Python service with a SQL database:

- Do not add `except Exception` or bare `except` (except where the brief lists one; log the class
  name and message).
- Keep fixed error codes, but attach the real cause: the exception class, a redacted detail and, for
  database errors, the SQL state.
- If writing a log or diagnostic file fails, print one short line to stderr and continue.
- Search list for reviews: `except Exception`, bare `except`, `except ...: pass`, `return None` /
  `return []` / `return {}` right after an except, `.get(key, default)` on required keys,
  `getattr(x, "y", None)`, `hasattr`, new `*_ENABLED` flags, `if x is None: return`.
