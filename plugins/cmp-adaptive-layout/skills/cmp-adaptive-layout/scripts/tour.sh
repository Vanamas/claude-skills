#!/bin/zsh
# Runs a Maestro flow on one device, checks the screenshots and joins them into <out-dir>/sheet.png.
# Usage: tour.sh <flow.yaml> <out-dir> <adb serial or simulator udid> [PORTRAIT|LANDSCAPE_LEFT]
# Needs maestro and ImageMagick. Screenshot names must start with a digit.
if (( $# < 3 )); then sed -n 2,4p "$0" >&2; exit 2; fi
flow=$1; out=${2:A}; device=$3; orientation=${4:-PORTRAIT}
mkdir -p "$out"

platform=ios
if adb -s "$device" get-state >/dev/null 2>&1; then
  platform=android
  scale=$(adb -s "$device" shell settings get system font_scale | tr -d '\r')
  if [[ $scale != 1.0 && $scale != null ]]; then
    echo "WARNING: font_scale is $scale on $device. Truncated text may not be a layout bug." >&2
  fi
fi

# setOrientation rejects a Maestro ${variable}, so the value goes into a copy of the flow.
run_flow="$out/.flow.yaml"
sed "s/__ORIENTATION__/$orientation/g" "$flow" > "$run_flow"
maestro --device "$device" test -e OUT="$out" "$run_flow"
flow_status=$?
rm -f "$run_flow"

shots=("$out"/[0-9]*.png(N))
if (( ${#shots} == 0 )); then echo "No screenshots in $out" >&2; exit 1; fi

thumbs=$(mktemp -d)
for shot in $shots; do
  size=($(magick identify -format '%w %h' "$shot"))
  rotate=0
  if [[ $orientation == LANDSCAPE* ]] && (( size[1] < size[2] )); then
    if [[ $platform == ios ]]; then
      rotate=90  # iOS screenshots come back unrotated
    else
      echo "WRONG ORIENTATION: ${shot:t} is ${size[1]}x${size[2]}" >&2
    fi
  fi
  magick "$shot" -rotate $rotate -resize '500x500>' "$thumbs/${shot:t}"
done
magick montage -font /System/Library/Fonts/Supplemental/Arial.ttf -label '%t' "$thumbs"/*.png \
  -tile 4x -geometry +5+5 -background '#555' "$out/sheet.png"
rm -rf "$thumbs"
echo "$out/sheet.png, flow exit $flow_status"
exit $flow_status
