import struct, math
from collections import defaultdict

def read_stl(path):
    with open(path,'rb') as f: data=f.read()
    if data[:5].lower()==b'solid' and b'facet' in data[:2000]:
        txt=data.decode('latin1'); tris=[]; cur=[]
        for line in txt.splitlines():
            s=line.strip().split()
            if s and s[0].lower()=='vertex':
                cur.append(tuple(float(x) for x in s[1:4]))
                if len(cur)==3: tris.append(tuple(cur)); cur=[]
        return tris
    n=struct.unpack('<I', data[80:84])[0]; tris=[]; off=84
    for i in range(n):
        v=struct.unpack('<12fH', data[off:off+50]); off+=50
        tris.append(((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11])))
    return tris

def write_stl_ascii(path, tris, name='mesh'):
    with open(path,'w') as f:
        f.write(f'solid {name}\n')
        for t in tris:
            f.write(' facet normal 0 0 0\n  outer loop\n')
            for p in t: f.write(f'   vertex {p[0]:.5f} {p[1]:.5f} {p[2]:.5f}\n')
            f.write('  endloop\n endfacet\n')
        f.write(f'endsolid {name}\n')

def components(tris):
    key=lambda p:(round(p[0],3),round(p[1],3),round(p[2],3))
    parent={}
    def find(a):
        while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    for t in tris:
        ks=[key(p) for p in t]
        for k in ks: parent.setdefault(k,k)
        union(ks[0],ks[1]); union(ks[1],ks[2])
    g=defaultdict(list)
    for t in tris: g[find(key(t[0]))].append(t)
    return sorted(g.values(), key=len, reverse=True)

def bbox(tris):
    xs=[p[0] for t in tris for p in t]; ys=[p[1] for t in tris for p in t]; zs=[p[2] for t in tris for p in t]
    return min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)

def rotate_about_axis(p, pt, axis, angle_deg):
    # Rodrigues rotation of point p about line (pt, axis unit) by angle (right-hand)
    import math
    a=math.radians(angle_deg)
    ux,uy,uz=axis
    n=math.sqrt(ux*ux+uy*uy+uz*uz); ux,uy,uz=ux/n,uy/n,uz/n
    x,y,z=p[0]-pt[0],p[1]-pt[1],p[2]-pt[2]
    c,s=math.cos(a),math.sin(a)
    dot=ux*x+uy*y+uz*z
    # v_rot = v cos + (u x v) sin + u (u.v)(1-cos)
    cx=uy*z-uz*y; cy=uz*x-ux*z; cz=ux*y-uy*x
    rx=x*c+cx*s+ux*dot*(1-c)
    ry=y*c+cy*s+uy*dot*(1-c)
    rz=z*c+cz*s+uz*dot*(1-c)
    return (rx+pt[0], ry+pt[1], rz+pt[2])
