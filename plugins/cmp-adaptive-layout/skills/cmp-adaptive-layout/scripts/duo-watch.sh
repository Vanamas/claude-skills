#!/bin/zsh
# Launches the app with the probe installed and records every pose change: a log line plus a
# screenshot of each display. Someone moves the device in Device Hub meanwhile, without tapping the app icon.
# Usage: duo-watch.sh <udid> <bundle-id> <outdir> <seconds> [launch args...]
DUO=$1; BUNDLE=$2; OUT=$3; SECS=$4; shift 4
mkdir -p "$OUT"; L="$OUT/console.log"
xcrun simctl launch --console-pty --terminate-running-process "$DUO" "$BUNDLE" "$@" > "$L" 2>&1 &
PID=$!
last=""; n=0; end=$(( $(date +%s) + SECS ))
while [ $(date +%s) -lt $end ]; do
  cur=$(grep -aE 'NATIVE_PROBE' "$L" | tail -1)
  if [ -n "$cur" ] && [ "$cur" != "$last" ]; then
    # Values pass through intermediates while the device moves; let them settle.
    sleep 1.5; cur=$(grep -aE 'NATIVE_PROBE' "$L" | tail -1); last="$cur"; n=$((n+1))
    { echo "#$n $cur"; grep -aE 'ADAPTIVE_PROBE' "$L" | tail -1 | sed 's/.*ADAPTIVE_PROBE //'; } >> "$OUT/log.txt"
    xcrun simctl io "$DUO" screenshot --display=primary "$OUT/$n-outer.png" >/dev/null 2>&1
    xcrun simctl io "$DUO" screenshot --display=primary-1 "$OUT/$n-inner.png" >/dev/null 2>&1
  fi
  sleep 1
done
kill $PID 2>/dev/null; echo "recorded $n poses in $OUT/log.txt"
