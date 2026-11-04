#!/bin/zsh
# Duo simulator helper. Usage:
#   duo-sim.sh setup            find or create a booted iPhone Duo, print its udid
#   duo-sim.sh shot <udid> <dir> [name]   screenshot outer and inner display
set -eu
DEVICE_TYPE=com.apple.CoreSimulator.SimDeviceType.iPhone-Duo

runtime() {
  # A generic 27.2 runtime lists Duo as unsupported, so ask each runtime rather than picking the newest.
  xcrun simctl list runtimes -j | /usr/bin/python3 -c '
import json, sys
wanted = "iPhone19,4"
rows = [r for r in json.load(sys.stdin)["runtimes"]
        if r.get("isAvailable") and r.get("platform") == "iOS"
        and any(d.get("productFamily") == "iPhone" and "Duo" in d.get("name", "") for d in r.get("supportedDeviceTypes", []))]
rows.sort(key=lambda r: [int(x) for x in r["version"].split(".")], reverse=True)
print(rows[0]["identifier"] if rows else "")'
}

case "${1:-}" in
  setup)
    udid=$(xcrun simctl list devices -j | /usr/bin/python3 -c '
import json, sys
for runtime, devices in json.load(sys.stdin)["devices"].items():
    for d in devices:
        if d.get("deviceTypeIdentifier", "").endswith("iPhone-Duo") and d.get("isAvailable"):
            print(d["udid"]); raise SystemExit')
    if [ -z "$udid" ]; then
      rt=$(runtime)
      if [ -z "$rt" ]; then
        echo "No runtime supports iPhone Duo. Needs Xcode 27.1+ and: xcodebuild -downloadPlatform iOS -architectureVariant arm64 (about 8 GB per image; check disk space first)." >&2
        exit 1
      fi
      udid=$(xcrun simctl create "iPhone Duo" "$DEVICE_TYPE" "$rt")
    fi
    xcrun simctl boot "$udid" 2>/dev/null || true
    xcrun simctl bootstatus "$udid" -b >/dev/null
    echo "$udid"
    ;;
  shot)
    udid=$2; dir=$3; name=${4:-shot}; mkdir -p "$dir"
    xcrun simctl io "$udid" screenshot --display=primary "$dir/$name-outer.png" >/dev/null
    xcrun simctl io "$udid" screenshot --display=primary-1 "$dir/$name-inner.png" >/dev/null
    echo "$dir/$name-outer.png"; echo "$dir/$name-inner.png"
    ;;
  *)
    sed -n '2,4p' "$0" >&2; exit 2
    ;;
esac
