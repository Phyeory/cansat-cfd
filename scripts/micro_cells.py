"""Read 0/cellVolume (from `checkMesh -writeAllFields`) and write an OpenFOAM cellSet
file of cells below a volume threshold.  usage: micro_cells.py CASE THRESHOLD"""
import sys, re
case, thr = sys.argv[1], float(sys.argv[2])
txt = open(f'{case}/0/cellVolume').read()
m = re.search(r'internalField\s+nonuniform\s+List<scalar>\s*\n?\s*(\d+)\s*\n?\s*\(', txt)
n = int(m.group(1)); body = txt[m.end():]
vals = [float(x) for x in re.findall(r'[-+\d.eE]+', body)[:n]]
ids = [i for i, v in enumerate(vals) if v < thr]
with open(f'{case}/constant/polyMesh/sets/microCells', 'w') as f:
    f.write('FoamFile { version 2.0; format ascii; class cellSet; location "constant/polyMesh/sets"; object microCells; }\n')
    f.write(f'{len(ids)}\n(\n' + '\n'.join(map(str, ids)) + '\n)\n')
print(f'microCells: {len(ids)} cells with V < {thr:.0e} m^3 (of {len(vals)}), min V = {min(vals):.2e}')
