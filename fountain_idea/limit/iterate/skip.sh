#!/bin/bash
# stops, as they start, the verdict cells of MY queues that are not needed (same settings already run under another name, or patient cells the budget track
# already ran on these seeds). Matches only commands writing to limit/iterate/out/verdict.jsonl.
end=$((SECONDS + 2700))
while [ $SECONDS -lt $end ]; do
  for pat in "iterate.fixed:best --channel awgn --snr=-15 " "iterate.fixed:best --channel awgn --snr=-12 " "8hs2-patient --channel awgn --snr=0 " "8hs2-patient --channel awgn --snr=-6 " "8hs2-patient --channel measured --snr=0 " "8hs2-patient --channel moderate --snr=0 " "8hs2-patient --channel disturbed --snr=0 "; do
    for p in $(pgrep -f -- "--modem $pat.*limit/iterate/out/verdict.jsonl"); do kill $p 2>/dev/null && echo "$(date +%H:%M:%S) skipped: $pat"; done
  done
  pgrep -f "limit/iterate/verdict.sh" > /dev/null || break
  sleep 3
done
