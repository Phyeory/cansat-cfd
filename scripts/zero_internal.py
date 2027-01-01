import sys, re
case = sys.argv[1]
def read_labels(path):
    txt = open(path).read()
    m = re.search(r'\n\s*(\d+)\s*\n\s*\(', txt)
    n = int(m.group(1)); body = txt[m.end():]
    return [int(x) for x in re.findall(r'\d+', body)][:n]
owner = read_labels(case + '/constant/polyMesh/owner')
neigh = read_labels(case + '/constant/polyMesh/neighbour')
ni = len(neigh)                      # faces 0..ni-1 are internal
ncell = max(max(owner), max(neigh) if neigh else 0) + 1
cnt = [0]*ncell
for f in range(ni): cnt[owner[f]] += 1      # owner of internal faces ONLY
for c in neigh: cnt[c] += 1
n0 = sum(1 for c in cnt if c == 0); n1 = sum(1 for c in cnt if c == 1)
print(f'cells={ncell} faces={len(owner)} internal={ni} boundary={len(owner)-ni}')
print(f'cells with 0 internal faces: {n0}')
print(f'cells with 1 internal face : {n1}')
zeros = [i for i,c in enumerate(cnt) if c == 0]
print('first zero-internal cells:', zeros[:8])
open('/tmp/zero_cells.txt','w').write('\n'.join(map(str,zeros)))
