#!/usr/bin/env bash
# Remove degenerate cells (owners of >70deg non-orthogonal / skew / high-aspect faces)
# and fold the exposed faces into the given wall patch.
# usage: ./clean_mesh.sh CASE WALLPATCH      e.g. ./clean_mesh.sh deployed vessel
set +eu
C=$1; WALL=$2
W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
source /nix/store/jacwy0wbjsi96zygndw0mjyjk64nzhhz-openfoam-unwrapped-2512/opt/OpenFOAM-2512/etc/bashrc 2>/dev/null
cd $W/cases/$C || exit 1

# 0/ must contain only the real fields (stale helper fields break subsetMesh)
for f in 0/*; do
  case "$(basename $f)" in U|p|k|omega|nut|nuTilda) ;; *) rm -f "$f" ;; esac
done
checkMesh -allGeometry -allTopology > log.checkMesh 2>&1   # generate all quality sets
checkMesh -allGeometry -writeAllFields > log.checkMeshWF 2>&1
python3 -I $W/micro_cells.py . 1e-10

# build the action list from the quality sets checkMesh actually wrote
# (the FIRST badCells action must be 'new' - 'add' on a missing set is fatal)
BAD=""
for fs in nonOrthoFaces skewFaces lowVolRatioFaces lowWeightFaces; do
  [ -f constant/polyMesh/sets/$fs ] && BAD="$BAD
    { name badCells; type cellSet; action add; source faceToCell; sets ( $fs ); option any; }"
done
for cs in microCells highAspectRatioCells oneInternalFaceCells lowDeterminantCells; do
  [ -f constant/polyMesh/sets/$cs ] && BAD="$BAD
    { name badCells; type cellSet; action add; source cellToCell; sets ( $cs ); }"
done
BAD="${BAD/action add/action new}"          # first one creates the set
{
  echo "FoamFile { version 2.0; format ascii; class dictionary; object topoSetDict; }"
  echo "actions"; echo "("
  echo "    { name keepCells; type cellSet; action new; source zoneToCell; zone fluid; }"
  echo "$BAD"
  echo "    // grow by one layer so no thin slivers are left beside the removed region"
  echo "    { name badFaces;  type faceSet; action new; source cellToFace; sets ( badCells ); option all; }"
  echo "    { name badCells;  type cellSet; action add; source faceToCell; sets ( badFaces ); option any; }"
  echo "    { name keepCells; type cellSet; action delete; source cellToCell; sets ( badCells ); }"
  echo ");"
} > system/topoSetDict.bad

topoSet -dict system/topoSetDict.bad > log.topoSet 2>&1
grep -E "now size" log.topoSet | tail -3
rm -rf constant/polyMesh.bak && cp -r constant/polyMesh constant/polyMesh.bak

# subset the mesh alone (fields moved aside: subsetMesh cannot map inletOutlet/uniform entries)
mv 0 0.fields
subsetMesh -overwrite keepCells -patch $WALL > log.subsetMesh 2>&1
rc=$?
mv 0.fields 0
echo "subsetMesh exit=$rc"
grep -E "Subset|Adding exposed|^\s+cells:" log.subsetMesh | tail -4

rm -rf [1-9]* postProcessing
checkMesh > log.checkMesh 2>&1
echo "after: $(grep -E '^\s+cells:' log.checkMesh | tr -s ' ') | $(grep 'Mesh non-orthogonality' log.checkMesh | tr -s ' ') | $(grep 'skewness' log.checkMesh | tr -s ' ' | cut -c1-40) | $(grep -E 'Failed|Mesh OK' log.checkMesh | tail -1) | $(grep 'Min volume' log.checkMesh | tr -s ' ' | cut -c1-40)"

# ---- post-pass: remove any cell with ZERO internal faces (zero pressure diagonal) ----
# These are created when the removal above walls-in a neighbour. They have no
# internal faces, so removing them exposes nothing new and the loop terminates.
for pass in 1 2 3 4 5 6; do
  n0=$(python3 -I $W/zero_internal.py . | awk '/0 internal faces/ {print $NF}')
  [ "$n0" = "0" ] && break
  echo "post-pass $pass: removing $n0 zero-internal-face cells"
  {
    echo 'FoamFile { version 2.0; format ascii; class cellSet; location "constant/polyMesh/sets"; object zeroInternal; }'
    echo "$(grep -c . /tmp/zero_cells.txt)"; echo "("; cat /tmp/zero_cells.txt; echo ")"
  } > constant/polyMesh/sets/zeroInternal
  cat > system/topoSetDict.zero <<'DICT2'
FoamFile { version 2.0; format ascii; class dictionary; object topoSetDict; }
actions
(
    { name keepCells; type cellSet; action new; source zoneToCell; zone fluid; }
    { name badCells;  type cellSet; action new; source cellToCell; sets ( zeroInternal ); }
    { name keepCells; type cellSet; action delete; source cellToCell; sets ( badCells ); }
);
DICT2
  topoSet -dict system/topoSetDict.zero > log.topoSet2 2>&1
  rm -rf constant/polyMesh.bak && cp -r constant/polyMesh constant/polyMesh.bak
  mv 0 0.fields; subsetMesh -overwrite keepCells -patch $WALL > log.subsetMesh2 2>&1; rc=$?; mv 0.fields 0
  [ $rc -ne 0 ] && { echo "post-pass subsetMesh failed"; break; }
done
python3 -I $W/zero_internal.py . | tail -2
rm -rf [1-9]* postProcessing
checkMesh -allGeometry > log.checkMesh 2>&1
echo "final: $(grep -E '^\s+cells:' log.checkMesh | tr -s ' ') | $(grep 'Mesh non-orthogonality' log.checkMesh | tr -s ' ') | $(grep -E 'Failed|Mesh OK' log.checkMesh | tail -1) | $(grep 'Min volume' log.checkMesh | tr -s ' ' | cut -c1-40)"
# leave only the real fields in 0/
for f in 0/*; do case "$(basename $f)" in U|p|k|omega|nut|nuTilda) ;; *) rm -f "$f" ;; esac; done
