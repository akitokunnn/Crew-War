#!/usr/bin/env bash
# Watchdog: the lead does not poll progress. It is woken only when the work is done or nobody is working.
#
# Usage (run it in the background):
#   bash watchdog.sh [-m MINUTES] [-H HOURS] [-d 'DONE_COMMAND'] [-c PR -r OWNER/REPO]
#                    [-p] [-P PROCESS_REGEX] [-x PATH_GLOB]... [--once] DIR...
#
# Once a minute it decides:
#   - DONE_COMMAND succeeds                         -> prints DONE, exits 0;
#   - otherwise "someone is working" if any of these holds:
#       -p   an executor process is running (default regex matches the dispatch launchers and
#            `codex exec`; override with -P). A long run counts as working, however long it takes;
#       -c   the pull request still has CI checks pending (needs the gh CLI);
#       DIR  a file under one of the directories changed in the last -m minutes (default 5).
#            node_modules is ignored; add more with -x (e.g. -x '*/tmp*' for test scratch folders
#            that leftover processes keep writing to);
#   - nobody is working                             -> prints STALLED with the last change, exits 1;
#   - it has been watching for -H hours (default 2) -> prints HEARTBEAT, exits 3. A hung process can look
#     "busy" forever; the heartbeat makes the lead check by hand, then start the watchdog again.
# --once prints BUSY / IDLE / DONE and exits 0, for a quick check at the end of a turn.
# Read-only: it never stops a process or touches a file.
set -u
stale=5
heartbeat=2
done_cmd=""
pr=""
repo=""
procs=0
proc_re='run_(codex|gemini|claude)\.py|codex(\.exe|\.js|\.cmd)?"? +exec'  # valid as ERE and .NET regex
once=0
excludes=('*/node_modules/*')
dirs=()
while [ $# -gt 0 ]; do
  case $1 in
    -m) stale=$2; shift 2 ;;
    -H) heartbeat=$2; shift 2 ;;
    -d) done_cmd=$2; shift 2 ;;
    -c) pr=$2; shift 2 ;;
    -r) repo=$2; shift 2 ;;
    -p) procs=1; shift ;;
    -P) procs=1; proc_re=$2; shift 2 ;;
    -x) excludes+=("$2"); shift 2 ;;
    --once) once=1; shift ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    -*) echo "unknown option: $1" >&2; exit 64 ;;
    *) dirs+=("$1"); shift ;;
  esac
done
for dir in "${dirs[@]+"${dirs[@]}"}"; do [ -e "$dir" ] || { echo "no such directory: $dir" >&2; exit 64; }; done

executors() {
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
      WATCHDOG_RE="$proc_re" powershell -NoProfile -Command \
        "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -match \$env:WATCHDOG_RE -and \$_.CommandLine -notmatch 'watchdog' } | ForEach-Object { \$_.ProcessId }" \
        2>/dev/null | tr -d '\r' | grep -v '^$' ;;
    *)
      pgrep -fl "$proc_re" 2>/dev/null | grep -v watchdog ;;
  esac
}

changed() {
  local not=()
  for x in "${excludes[@]}"; do not+=(-not -path "$x"); done
  find "${dirs[@]}" "$@" -type f "${not[@]}" 2>/dev/null
}

state() {
  if [ -n "$done_cmd" ] && bash -c "$done_cmd" >/dev/null 2>&1; then echo DONE; return; fi
  if [ $procs = 1 ] && [ -n "$(executors)" ]; then echo "BUSY executor running"; return; fi
  if [ -n "$pr" ] && gh pr checks "$pr" ${repo:+--repo "$repo"} 2>/dev/null | grep -q $'\tpending\t'; then echo "BUSY CI running"; return; fi
  if [ ${#dirs[@]} -gt 0 ] && [ -n "$(changed -mmin -"$stale" | head -1)" ]; then echo "BUSY files changed in the last ${stale} min"; return; fi
  echo IDLE
}

if [ $once = 1 ]; then state; exit 0; fi
began=$(date +%s)
last=""
while true; do
  s=$(state)
  [ "$s" != "$last" ] && echo "$(date '+%F %T') $s"
  last=$s
  case $s in
    DONE) exit 0 ;;
    IDLE)
      latest=""
      [ ${#dirs[@]} -gt 0 ] && latest=$(changed -exec ls -1t {} + 2>/dev/null | head -1)
      echo "STALLED no executor, no pending CI, no file changes for ${stale} min; last change: ${latest:-none}"
      exit 1 ;;
  esac
  if [ $(( $(date +%s) - began )) -ge $((heartbeat * 3600)) ]; then
    echo "HEARTBEAT watched for ${heartbeat} h; check that every session is really running, then restart the watchdog"
    exit 3
  fi
  sleep 60
done
