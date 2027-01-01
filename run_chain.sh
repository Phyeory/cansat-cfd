#!/usr/bin/env bash
# Run the three simpleFoam cases sequentially; stop each when C_D plateaus
# (|relative change| < TOL over the last WINDOW samples) or at endTime.
set +eu
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
source /nix/store/jacwy0wbjsi96zygndw0mjyjk64nzhhz-openfoam-unwrapped-2512/opt/OpenFOAM-2512/etc/bashrc 2>/dev/null
TOL=0.01; WINDOW=6        # 6 samples x 10 iters = 50 iterations
rm -f $W/run_chain.done; : > $W/log_run_chain.txt
for C in deployed stowed fin; do
  cd $W/cases/$C || continue
  rm -rf [1-9]* postProcessing
  echo "[$(date +%T)] starting $C" >> $W/log_run_chain.txt
  simpleFoam > log.simpleFoam 2>&1 &
  PID=$!
  reason="endTime"
  while kill -0 $PID 2>/dev/null; do
    sleep 60
    f=$W/cases/$C/postProcessing/forceCoeffs/0/forceCoeffs.dat
    [ -f $f ] || continue
    n=$(grep -vc '^#' $f); [ "$n" -ge 12 ] || continue
    set -- $(grep -v '^#' $f | tail -n $WINDOW | awk '{print $3}' | sort -g | sed -n '1p;$p')
    lo=$1; hi=$2
    if awk -v a=$lo -v b=$hi -v t=$TOL 'BEGIN{exit !(b>0 && (b-a)/b < t)}'; then
      kill $PID; wait $PID 2>/dev/null; reason="Cd plateau (last $WINDOW samples within $TOL)"
      break
    fi
  done
  wait $PID 2>/dev/null
  echo "[$(date +%T)] finished $C ($reason) iters=$(grep -c '^Time = ' log.simpleFoam) Cd=$(grep -v '^#' postProcessing/forceCoeffs/0/forceCoeffs.dat 2>/dev/null | tail -1 | awk '{print $3}')" >> $W/log_run_chain.txt
done
echo ALLDONE > $W/run_chain.done
