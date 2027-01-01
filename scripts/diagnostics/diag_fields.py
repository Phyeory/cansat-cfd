"""Where are the extreme omega/k/nut values? usage: python3 -I diag_fields.py CASE TIME"""
import sys, re, math
case, t = sys.argv[1], sys.argv[2]
def rd_scalar(path):
    txt = open(path).read()
    m = re.search(r'internalField\s+nonuniform\s+List<scalar>\s*\n?\s*(\d+)\s*\n?\s*\(', txt)
    if not m: return None
    n = int(m.group(1)); body = txt[m.end():]
    return [float(x) for x in re.findall(r'[-+\d.eE]+', body)[:n]]
def rd_vec(path):
    txt = open(path).read()
    m = re.search(r'internalField\s+nonuniform\s+List<vector>\s*\n?\s*(\d+)\s*\n?\s*\(', txt)
    n = int(m.group(1)); body = txt[m.end():]
    return [tuple(float(v) for v in p.split()) for p in re.findall(r'\(([^()]+)\)', body)[:n]]
C = rd_vec(f'{case}/{t}/C')
for f in ('omega', 'k', 'nut', 'p'):
    v = rd_scalar(f'{case}/{t}/{f}')
    if v is None: print(f, 'not nonuniform'); continue
    imax = max(range(len(v)), key=lambda i: v[i]); imin = min(range(len(v)), key=lambda i: v[i])
    big = [i for i, x in enumerate(v) if x > (1e4 if f == 'omega' else 10.0)]
    print(f'{f:6s} min {v[imin]:.3e} (cell {imin})  max {v[imax]:.3e} (cell {imax})  n>thr={len(big)}')
    for lab, i in (('max', imax), ('min', imin)):
        c = C[i]; r = math.hypot(c[0], c[1]) * 1000
        print(f'      {lab} at x={c[0]*1000:7.2f} y={c[1]*1000:7.2f} z={c[2]*1000:7.2f} mm  (r={r:6.2f} mm)')
    if big:
        rs = [math.hypot(C[i][0], C[i][1]) * 1000 for i in big]; zs = [C[i][2] * 1000 for i in big]
        print(f'      cells>thr: r in [{min(rs):.1f},{max(rs):.1f}] mm, z in [{min(zs):.1f},{max(zs):.1f}] mm')
U = rd_vec(f'{case}/{t}/U')
if U:
    sp = [math.sqrt(u[0]**2 + u[1]**2 + u[2]**2) for u in U]
    imax = max(range(len(sp)), key=lambda i: sp[i])
    print(f'|U| max {sp[imax]:.2f} m/s at x={C[imax][0]*1000:.1f} y={C[imax][1]*1000:.1f} z={C[imax][2]*1000:.1f} mm;  n(|U|>30)={sum(1 for s in sp if s>30)}')
