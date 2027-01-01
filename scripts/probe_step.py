"""Parse STEP AP242 TEXT to find cylinder entities (bores) and which solid owns them."""
import re, sys, math

def load(path):
    txt = open(path, 'r', errors='replace').read()
    body = txt.split('DATA;', 1)[1]
    ents = {}
    for m in re.finditer(r'#(\d+)\s*=\s*(.*?);', body, flags=re.S):
        eid = int(m.group(1)); ents[eid] = ' '.join(m.group(2).split())
    return ents

def refs(s):
    return [int(x) for x in re.findall(r'#(\d+)', s)]

def parse_pts(ents):
    pts = {}
    for eid, s in ents.items():
        m = re.match(r'CARTESIAN_POINT\s*\(\s*\'[^\']*\'\s*,\s*\(([^)]*)\)', s)
        if m:
            v = [float(x) for x in m.group(1).split(',')]
            pts[eid] = v
    dirs = {}
    for eid, s in ents.items():
        m = re.match(r'DIRECTION\s*\(\s*\'[^\']*\'\s*,\s*\(([^)]*)\)', s)
        if m:
            dirs[eid] = [float(x) for x in m.group(1).split(',')]
    return pts, dirs

def main(path):
    ents = load(path)
    pts, dirs = parse_pts(ents)
    # axis placements
    axes = {}
    for eid, s in ents.items():
        m = re.match(r'AXIS2_PLACEMENT_3D\s*\(', s)
        if m:
            r = refs(s)
            # refs: location pt, axis dir, ref dir
            if len(r) >= 3 and r[0] in pts and r[1] in dirs and r[2] in dirs:
                axes[eid] = (pts[r[0]], dirs[r[1]], dirs[r[2]])
    cyl = []
    for eid, s in ents.items():
        m = re.match(r'CYLINDRICAL_SURFACE\s*\(', s)
        if m:
            r = refs(s)
            # CYLINDRICAL_SURFACE('name', placement, radius)
            mm = re.search(r'\)\s*,\s*([0-9.eE+-]+)\s*\)$', s)
            rad = float(mm.group(1)) if mm else None
            if r and r[0] in axes:
                cyl.append((eid, rad, axes[r[0]][0], axes[r[0]][1]))
    print('== cylinders ==')
    for eid, rad, p, d in sorted(cyl, key=lambda c: (c[1] or 0)):
        print(f'#{eid} r={rad} pt=({p[0]:.3f},{p[1]:.3f},{p[2]:.3f}) dir=({d[0]:.3f},{d[1]:.3f},{d[2]:.3f})')

    # which solid owns each face/surface: walk solid -> shell -> faces -> surfaces
    owner = {}   # entity id -> solid brep id
    solids = []
    for eid, s in ents.items():
        if s.startswith('MANIFOLD_SOLID_BREP'):
            r = refs(s); solids.append((eid, r[-1]))
    print('== solids ==')
    for sid, shell in solids:
        # BFS from shell id
        seen = set(); stack = [shell]
        while stack:
            x = stack.pop()
            if x in seen or x not in ents: continue
            seen.add(x); stack.extend(refs(ents[x]))
        xs = [pts[i] for i in seen if i in pts]
        if xs:
            bb = (min(p[0] for p in xs), max(p[0] for p in xs), min(p[1] for p in xs), max(p[1] for p in xs), min(p[2] for p in xs), max(p[2] for p in xs))
        else:
            bb = None
        # cylinders inside this solid
        cy = [(eid, rad, p, d) for (eid, rad, p, d) in cyl if eid in seen]
        print(f'solid #{sid}: ents={len(seen)} bbox=({bb[0]:.2f},{bb[1]:.2f}) x ({bb[2]:.2f},{bb[3]:.2f}) x ({bb[4]:.2f},{bb[5]:.2f})')
        for eid, rad, p, d in sorted(cy, key=lambda c: c[1] or 0):
            if rad is not None and rad < 3:
                print(f'    cyl #{eid} r={rad} pt=({p[0]:.3f},{p[1]:.3f},{p[2]:.3f}) dir=({d[0]:.3f},{d[1]:.3f},{d[2]:.3f})')

if __name__ == '__main__':
    main(sys.argv[1])
