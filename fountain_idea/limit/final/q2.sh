cd "$(dirname "$0")/.."
while pgrep -f "[b]ench.py --modem 8hs2-patient" >/dev/null; do sleep 1; done
bash final/run.sh "final awgn -12" "final disturbed,moderate,measured,quiet -12" "final awgn -15,-9,-6,-3,0" "final disturbed,moderate,measured,quiet -6,0"
