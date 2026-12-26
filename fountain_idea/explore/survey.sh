#!/usr/bin/env bash
# Record several bands at once from public UberSDR receivers, then search each recording for Codec2 packets and
# measure how many added DATAC3 and DATAC4 packets survive on that band.
#
#   survey.sh record DIR [CHUNKS] [SECONDS]    default 3 chunks of 598 s; 48 kHz IQ is about 0.7 GB per stream per hour
#   survey.sh analyze DIR                      safe to run while recording; skips finished files
#   survey.sh paths DIR                        find VARA frames in the recordings, then rebuild paths.npz from every
#                                              recording under explore/recordings (about 75 s each for new ones)
#
# Set STREAMS to change what is recorded, one "name host centre_Hz" per line. These are volunteers' receivers:
# keep to one or two streams each.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); CMD=${1:?record, analyze or paths}; DIR=${2:?folder}; mkdir -p "$DIR/out"
STREAMS=${STREAMS:-"s55hh s55hh.tunnel.ubersdr.org 7060000
k3fef ubersdr.k3fef.com 7060000
k3fef ubersdr.k3fef.com 18105000
k1jfj k1jfj.tunnel.ubersdr.org 14100000
ea8df4ue ea8-df4ue.tunnel.ubersdr.org 14100000
n3nyn n3nyn.tunnel.ubersdr.org 10140000
k5jbt k5jbt.tunnel.ubersdr.org 21090000
k5jbt k5jbt.tunnel.ubersdr.org 28100000
wessex wessex.zapto.org 3585000"}
if [ "$CMD" = record ]; then
  while read -r name host hz; do
    ( for _ in $(seq "${3:-3}"); do
        "$HERE/vendor/iq-recorder" -host "$host" -port 443 -ssl -name "$name" -frequency "$hz" -mode iq48 \
          -duration "${4:-598}" -align=false -output-dir "$DIR" >> "$DIR/${name}_$hz.log" 2>&1; sleep 1
      done ) &
  done <<< "$STREAMS"
  # who FreeDATA lists as active meanwhile
  end=$(( $(date +%s) + ${3:-3} * ${4:-598} ))
  while [ "$(date +%s)" -lt $end ]; do echo "$(date -u +%FT%TZ) $(curl -s -m 20 https://api.freedata.app/explorer.php)" >> "$DIR/freedata_stations.txt"; sleep 60; done
  wait
elif [ "$CMD" = paths ]; then
  mkdir -p "$DIR/hits"
  for f in "$DIR"/*_20??-*.wav; do
    h="$DIR/hits/$(basename "$f" .wav)"; ls "$h"*.jsonl > /dev/null 2>&1 || uv run -q "$HERE/vara.py" "$f" --levels 500 --no-control --out "$h.jsonl" > "$h.txt"
  done
  # recordings with at least one checksum-passing frame
  grep -rl --include='*.jsonl' '"hex": "' "$HERE/recordings" | sed -E 's#/hits/([^/]*Z)(\.[a-z]+)?\.jsonl$#/\1.wav#' | sort -u | tr '\n' '\0' | xargs -0 uv run -q "$HERE/paths.py" measure
else
  for f in "$DIR"/*_20??-*.wav; do
    b=$(basename "$f" .wav); band=$(echo "$b" | cut -d_ -f1,2)
    [ -e "$DIR/out/$b.real" ] || uv run -q "$HERE/datac.py" "$f" --modes DATAC0,DATAC3,DATAC4,DATAC13,DATAC14 > "$DIR/out/$b.real"
    for place in random clear; do
      [ -e "$DIR/out/$band.$place" ] || uv run -q "$HERE/datac.py" "$f" --inject "${SNRS:-0,3,6,10}" --each "${EACH:-30}" --place $place --modes DATAC3,DATAC4 > "$DIR/out/$band.$place"
    done
  done
  tail -n +1 "$DIR"/out/*
fi
