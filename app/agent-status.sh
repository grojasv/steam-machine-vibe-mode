#!/bin/bash
# Runs inside Ubuntu. Prints "folder<TAB>working|waiting|both" for each given project folder with an active agent.
export PATH="$HOME/.local/bin:$PATH"
one() {
  t3 thread list --project "$1" --json 2>/dev/null | jq -r --arg d "$1" '
    [.[] | select(.settled|not) | if .waitingForInput then "waiting"
      elif (.status|IN("running","queued","starting","pending")) or ((.pendingBackgroundTasks|length)>0) then "working" else empty end]
    | if index("waiting") and index("working") then "both" elif index("waiting") then "waiting" elif length>0 then "working" else empty end | "\($d)\t\(.)"'
}
export -f one
printf '%s\0' "$@" | xargs -0 -P 4 -I{} bash -c 'one "$1"' _ {}
exit 0
