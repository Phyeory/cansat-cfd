#!/usr/bin/env bash
# Convert a Gmsh mesh to OpenFOAM, check it, and launch simpleFoam.
# usage: ./run_case.sh CONFIG   (CONFIG = deployed | stowed | fin)
set -u
C=$1
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
cd $W
rm -rf cases/$C/constant/polyMesh cases/$C/[1-9]* 2>/dev/null
python3 make_case.py $C > /dev/null
echo "[$C] gmshToFoam ..."
gmshToFoam $W/$C.msh -case $W/cases/$C -scale 0.001 > $W/cases/$C/log.gmshToFoam 2>&1 || { echo "[$C] gmshToFoam FAILED"; tail -20 $W/cases/$C/log.gmshToFoam; exit 1; }
# reorder patches: rename default patch to 'sides' if present
cd $W/cases/$C
changeDictionary -dict system/changePatchDict > log.changeDict 2>&1 || true
echo "[$C] checkMesh ..."
checkMesh > log.checkMesh 2>&1
grep -E "cells:|faces:|points:|Max cell openness|Max aspect ratio|Mesh non-orthogonality|skewness|boundary openness|non-orthogonality|Failed|Mesh OK" log.checkMesh | head -12
echo "[$C] launching simpleFoam ..."
nohup simpleFoam > log.simpleFoam 2>&1 &
echo "[$C] simpleFoam PID $!"
