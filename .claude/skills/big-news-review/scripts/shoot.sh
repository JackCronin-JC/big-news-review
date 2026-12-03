#!/bin/bash
# Phone screenshots and a horizontal-overflow check for a built page.
# usage: shoot.sh <site_dir> <page_path> <out_dir>      e.g. shoot.sh ./site week-12/index.html ./shots
# Headless Chrome clamps windows to >= 500 px wide, so the page is loaded inside a 390 px and a
# 360 px iframe on a wrapper page. Writes <out_dir>/phone-390.png and phone-360.png (full height)
# and prints, per width, scrollWidth vs clientWidth and any element wider than the viewport
# (outside .scroll containers). Exit 1 if either width overflows. CHROME=<binary> overrides the browser.
set -u
SITE="$1"; PAGE="$2"; OUT="$3"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$CHROME" ] || { echo "Chrome not found: set CHROME=<binary>" >&2; exit 2; }
SITE="$(cd "$SITE" && pwd)"
[ -f "$SITE/$PAGE" ] || { echo "no such page: $SITE/$PAGE" >&2; exit 2; }
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
URL="file://$SITE/$PAGE"
FLAGS=(--headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --no-first-run --no-default-browser-check "--user-data-dir=$OUT/.chrome-profile")
rc=0

for W in 390 360; do
  # 1. measure: load the page in a W px iframe, report scroll/client widths, wide elements and the full height
  cat > "$OUT/measure-$W.html" <<EOF
<!doctype html><html><body style="margin:0"><iframe id="f" src="$URL" style="width:${W}px;height:800px;border:0"></iframe>
<pre id="out">pending</pre>
<script>
document.getElementById('f').onload=function(){setTimeout(function(){
 var d=document.getElementById('f').contentDocument, e=d.documentElement;
 var wide=[].slice.call(d.querySelectorAll('body *')).filter(function(n){var r=n.getBoundingClientRect();return r.right>e.clientWidth+1 && !n.closest('.scroll') && getComputedStyle(n).position!=='fixed';}).slice(0,8).map(function(n){return n.tagName+'.'+n.className+' '+Math.round(n.getBoundingClientRect().right)});
 document.getElementById('out').textContent='W$W scrollWidth='+e.scrollWidth+' clientWidth='+e.clientWidth+' height='+e.scrollHeight+' wide='+JSON.stringify(wide);
},1500)};
</script></body></html>
EOF
  DOM="$("$CHROME" "${FLAGS[@]}" --window-size=500,900 --virtual-time-budget=8000 --dump-dom "file://$OUT/measure-$W.html" 2>/dev/null)"
  LINE="$(printf '%s' "$DOM" | grep -o "W$W scrollWidth=[^<]*" | head -1)"
  if [ -z "$LINE" ]; then echo "W$W: no measurement (page did not load)" >&2; rc=1; continue; fi
  echo "$LINE"
  SW="$(printf '%s' "$LINE" | sed -E 's/.*scrollWidth=([0-9]+).*/\1/')"
  CW="$(printf '%s' "$LINE" | sed -E 's/.*clientWidth=([0-9]+).*/\1/')"
  H="$(printf '%s' "$LINE" | sed -E 's/.*height=([0-9]+).*/\1/')"
  if [ "$SW" -gt "$CW" ]; then echo "W$W: OVERFLOW ($SW > $CW)"; rc=1; else echo "W$W: no horizontal overflow ($SW <= $CW)"; fi
  # 2. screenshot: one full-height iframe
  cat > "$OUT/shot-$W.html" <<EOF
<!doctype html><html><body style="margin:0;background:#111"><iframe src="$URL#top" style="width:${W}px;height:${H}px;border:0;display:block"></iframe></body></html>
EOF
  "$CHROME" "${FLAGS[@]}" --window-size=500,"$H" --virtual-time-budget=8000 --screenshot="$OUT/phone-$W.png" "file://$OUT/shot-$W.html" >/dev/null 2>&1
  [ -s "$OUT/phone-$W.png" ] && echo "W$W: wrote $OUT/phone-$W.png (${W} x ${H} page in a 500 x ${H} window)" || { echo "W$W: screenshot failed" >&2; rc=1; }
done
exit $rc
