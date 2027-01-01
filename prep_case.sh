#!/usr/bin/env bash
# Convert CONFIG.msh to OpenFOAM (mm -> m), write case files, remove degenerate cells.
# usage: ./prep_case.sh CONFIG WALLPATCH      e.g. ./prep_case.sh deployed vessel
set +eu
C=$1; WALL=$2
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
source /nix/store/jacwy0wbjsi96zygndw0mjyjk64nzhhz-openfoam-unwrapped-2512/opt/OpenFOAM-2512/etc/bashrc 2>/dev/null
cd $W/cases/$C || exit 1
rm -rf constant/polyMesh constant/polyMesh.bak [1-9]* postProcessing 0.fields
(cd $W && python3 make_case.py $C > /dev/null)
gmshToFoam ../../$C.msh > log.gmshToFoam 2>&1 || { echo "[$C] gmshToFoam FAILED"; exit 1; }
transformPoints -scale '(0.001 0.001 0.001)' > log.transformPoints 2>&1 || { echo "[$C] transformPoints FAILED"; exit 1; }
(cd $W && python3 make_case.py $C > /dev/null)       # rewrite wall patch types + field entries
echo "[$C] converted: $(grep -E '^\s+cells:' <(checkMesh 2>&1) | tr -s ' ')"
bash $W/clean_mesh.sh $C $WALL 2>&1 | grep -E "microCells|post-pass|final:"
(cd $W && python3 make_case.py $C > /dev/null)       # final field files (0/ stripped by cleanup)
echo "[$C] ready"
