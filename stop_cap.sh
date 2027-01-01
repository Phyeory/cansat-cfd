#!/usr/bin/env bash
# Stop each running simpleFoam case when its iteration count reaches CAP.
# Identifies cases from /proc/<pid>/cwd (NOT from log text, which can be stale).
CAP=${1:-300}
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
while true; do
  n=0
  for pid in $(pgrep -x simpleFoam); do
    n=$((n+1))
    cur=$(basename "$(readlink /proc/$pid/cwd 2>/dev/null)")
    it=$(grep -c '^Time = ' "$W/cases/$cur/log.simpleFoam" 2>/dev/null || echo 0)
    if [ "${it:-0}" -ge "$CAP" ]; then
      echo "[$(date +%T)] cap $CAP reached for $cur (iter=$it) -> stopping pid $pid"
      kill $pid
    fi
  done
  [ "$n" = 0 ] && { [ -f $W/run_chain.done ] && break; [ -f $W/all_cases_done ] && break; }
  sleep 20
done
echo "[$(date +%T)] stopper exit"