#!/usr/bin/env bash
# Run the CanSat cases sequentially with Spalart-Allmaras, stopping each when
# C_D plateaus (last WINDOW samples within TOL) or when endTime is reached.
# deployed is already running when this script is launched; stowed and fin are started here.
set +eu
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
source /nix/store/jacwy0wbjsi96zygndw0mjyjk64nzhhz-openfoam-unwrapped-2512/opt/OpenFOAM-2512/etc/bashrc 2>/dev/null
TOL=0.01; WINDOW=6       # 6 samples x 10 iterations = 50 iterations
log() { echo "[$(date +%T)] $*" >> $W/log_run_chain.txt; }

monitor_case() {  # $1 = case name (assumes its simpleFoam is running)
  local C=$1
  local f=$W/cases/$C/postProcessing/forceCoeffs/0/coefficient.dat
  local L=$W/cases/$C/log.simpleFoam
  local it
  while pgrep -x simpleFoam >/dev/null; do
    sleep 60
    [ -f "$f" ] || continue
    it=$(grep -c '^Time = ' "$L" 2>/dev/null)
    [ "$it" -ge 80 ] || continue
    [ "$(grep -vc '^#' "$f")" -ge $((WINDOW+1)) ] || continue
    local lo hi
    lo=$(grep -v '^#' "$f" | tail -n $WINDOW | awk '{print $2}' | sort -g | sed -n '1p')
    hi=$(grep -v '^#' "$f" | tail -n $WINDOW | awk '{print $2}' | sort -g | sed -n '$p')
    if awk -v a=$lo -v b=$hi -v t=$TOL 'BEGIN{exit !(b>0 && (b-a)/b < t)}'; then
      pkill -x simpleFoam
      sleep 2
      log "$C finished (Cd plateau: $lo..$hi) iters=$it"
      return 0
    fi
    log "$C running: iters=$it Cd(last)=$(grep -v '^#' "$f" | tail -1 | awk '{print $2}')"
  done
  log "$C finished (endTime/exit) iters=$it"
}

cd $W
if pgrep -x simpleFoam >/dev/null; then
  log "monitoring deployed (already running)"
else
  rm -f $W/log_run_chain.txt
  log "deployed not found running — starting it"
  ( cd $W/cases/deployed && rm -rf [1-9]* postProcessing && nohup simpleFoam > log.simpleFoam 2>&1 & )
  sleep 3
fi
monitor_case deployed

for C in stowed fin; do
  while pgrep -x simpleFoam >/dev/null; do sleep 3; done
  cd $W/cases/$C || continue
  rm -rf [1-9]* postProcessing
  log "starting $C"
  nohup simpleFoam > log.simpleFoam 2>&1 &
  sleep 3
  monitor_case $C
done
echo ALLDONE > $W/run_chain.done
log "ALLDONE"