cd "$(dirname "$0")/.."
while pgrep -f "[r]un.sh no_splice moderate" >/dev/null; do sleep 1; done
bash final/run.sh "final45 disturbed,moderate,measured -12"
