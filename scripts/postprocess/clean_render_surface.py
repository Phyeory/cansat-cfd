"""Build clean wall-surface VTK files for the renders.

The CFD wall patches include triangles that stick out as spikes: they are the
boundary faces of cells removed by the mesh-cleaning step (subsetMesh folds
exposed internal faces into the wall patch).  They are harmless for the
solution (we already analysed their negligible force contribution) but they
look bad in the 3-D pictures.  This script filters those out geometrically
and writes clean .vtp files under <VTK dir>/boundary_clean/ for scripts/postprocess/render_vtk.py.

Rules (all vertices of a triangle must satisfy):
  vessel  (deployed, stowed):  r <= 33.6 mm  and  -1 <= z <= 104.5 mm
  fin     (deployed)        :  33.4 <= r <= 99 mm  and  17 <= z <= 28.5 mm  (blade only)
  fin     (stowed)          :  r <= 33.6 mm
  fin     (single fin)      :  r <= 50 mm   (drops the 20 far-field stray faces)
"""
import sys, os
import numpy as np
import xml.etree.ElementTree as ET


def read_vtp(path):
    root = ET.parse(path).getroot()
    piece = root.find('.//Piece')
    npolys = int(piece.get('NumberOfPolys'))
    npts = int(piece.get('NumberOfPoints'))
    pts = None; con = None; off = None
    pd = {}; cd = {}
    for sec in piece:
        if sec.tag == 'Points':
            for da in sec.findall('DataArray'):
                pts = np.array(da.text.split(), float).reshape(-1, 3)
        elif sec.tag == 'Polys':
            for da in sec.findall('DataArray'):
                nm = da.get('Name', '')
                if nm == 'connectivity':
                    con = np.array(da.text.split(), int)
                elif nm == 'offsets':
                    off = np.array(da.text.split(), int)
        elif sec.tag == 'PointData':
            for da in sec.findall('DataArray'):
                nm = da.get('Name', '')
                nc = int(da.get('NumberOfComponents', 1) or 1)
                v = np.array(da.text.split(), float)
                if v.size:
                    pd[nm] = v.reshape(-1, nc)
        elif sec.tag == 'CellData':
            for da in sec.findall('DataArray'):
                nm = da.get('Name', '')
                nc = int(da.get('NumberOfComponents', 1) or 1)
                v = np.array(da.text.split(), float)
                if v.size:
                    cd[nm] = v.reshape(-1, nc)
    return pts, con, off, pd, cd


def fmt(arr):
    if arr.ndim == 1:
        return ' '.join('%.6g' % x for x in arr)
    return ' '.join(' '.join('%.6g' % x for x in row) for row in arr)


def write_vtp(path, pts, tris, pd, cd):
    """pts (N,3) float; tris (M,3) int (indices into pts); pd/cd dict name->(N|M, c)."""
    npts = len(pts); npoly = len(tris)
    lines = ['<?xml version="1.0"?>',
             '<VTKFile type="PolyData" version="1.0" byte_order="LittleEndian">',
             '  <PolyData>',
             f'    <Piece NumberOfPoints="{npts}" NumberOfPolys="{npoly}">']
    lines.append('      <PointData>')
    for nm, arr in pd.items():
        nc = arr.shape[1] if arr.ndim == 2 else 1
        if nc > 1:
            lines.append(f'        <DataArray type="Float32" Name="{nm}" NumberOfComponents="{nc}" format="ascii">')
        else:
            lines.append(f'        <DataArray type="Float32" Name="{nm}" format="ascii">')
        lines.append(fmt(arr))
        lines.append('        </DataArray>')
    lines.append('      </PointData>')
    lines.append('      <CellData>')
    for nm, arr in cd.items():
        nc = arr.shape[1] if arr.ndim == 2 else 1
        if nc > 1:
            lines.append(f'        <DataArray type="Float32" Name="{nm}" NumberOfComponents="{nc}" format="ascii">')
        else:
            lines.append(f'        <DataArray type="Float32" Name="{nm}" format="ascii">')
        lines.append(fmt(arr))
        lines.append('        </DataArray>')
    lines.append('      </CellData>')
    lines.append('      <Points>')
    lines.append('        <DataArray type="Float32" Name="Points" NumberOfComponents="3" format="ascii">')
    lines.append(fmt(pts))
    lines.append('        </DataArray>')
    lines.append('      </Points>')
    lines.append('      <Polys>')
    lines.append('        <DataArray type="Int32" Name="connectivity" format="ascii">')
    lines.append(' '.join(str(i) for i in tris.ravel()))
    lines.append('        </DataArray>')
    lines.append('        <DataArray type="Int32" Name="offsets" format="ascii">')
    lines.append(' '.join(str(x) for x in range(3, 3 * npoly + 1, 3)))
    lines.append('        </DataArray>')
    lines.append('      </Polys>')
    lines.append('    </Piece>')
    lines.append('  </PolyData>')
    lines.append('</VTKFile>')
    with open(path, 'w') as f:
        f.write('\n'.join(lines))


def filter_patch(cfg, patch, path, outpath):
    pts, con, off, pd, cd = read_vtp(path)
    # triangles from offsets (all files are triangulated)
    tris = con.reshape(-1, 3) if len(con) == 3 * len(off) else None
    if tris is None:
        # generic fan decode
        tris = []
        st = 0
        for o in off:
            idx = con[st:o]; st = o
            for k in range(1, len(idx) - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
        tris = np.array(tris, int)
    v = pts[tris]                      # (M,3,3)
    r = np.hypot(v[:, :, 0], v[:, :, 1]) * 1000.0
    z = v[:, :, 2] * 1000.0
    if patch == 'vessel':
        keep = (r <= 31.45).all(axis=1) & (z >= -1.0).all(axis=1) & (z <= 104.5).all(axis=1)
    elif patch == 'fin' and cfg == 'deployed':
        keep = (r >= 33.4).all(axis=1) & (r <= 99.0).all(axis=1) & (z >= 17.0).all(axis=1) & (z <= 28.5).all(axis=1)
    elif patch == 'fin' and cfg == 'stowed':
        keep = (r <= 31.45).all(axis=1)
    elif patch == 'fin' and cfg == 'fin':
        keep = (r <= 50.0).all(axis=1)
    else:
        keep = np.ones(len(tris), bool)
    sel = tris[keep]
    if len(sel) == 0:
        if os.path.exists(outpath): os.remove(outpath)
        print(f'{cfg}/{patch}: nothing kept -> no file')
        return
    # reindex vertices
    used = np.unique(sel)
    remap = -np.ones(len(pts), int); remap[used] = np.arange(len(used))
    newpts = pts[used]
    newtris = remap[sel]
    newpd = {}
    for nm, arr in pd.items():
        if arr.shape[0] == len(pts):
            newpd[nm] = arr[used]
    newcd = {}
    for nm, arr in cd.items():
        if arr.shape[0] == len(tris):
            newcd[nm] = arr[keep]
    write_vtp(outpath, newpts, newtris, newpd, newcd)
    print(f'{cfg}/{patch}: kept {keep.sum()}/{len(tris)} tris ({len(used)} pts) -> {outpath}')



def build_smooth_can(cfg, orig_vessel_path, outpath):
    """Smooth Ø66 mm (r = 33) cylinder z 0..103.06 with caps; pressure sampled from
    the original vessel wall points by nearest neighbour (for surface-colour plots)."""
    R = 0.033; ZT = 0.10306
    nth, nz = 72, 22
    pts = []
    for k in range(nz + 1):
        z = ZT * k / nz
        for i in range(nth):
            a = 2.0 * np.pi * i / nth
            pts.append((R * np.cos(a), R * np.sin(a), z))
    def idx(k, i): return k * nth + (i % nth)
    tris = []
    for k in range(nz):
        for i in range(nth):
            a, b, c, d = idx(k, i), idx(k, i + 1), idx(k + 1, i + 1), idx(k + 1, i)
            tris.append((a, b, c)); tris.append((a, c, d))
    c_top = len(pts); pts.append((0.0, 0.0, ZT))
    c_bot = len(pts); pts.append((0.0, 0.0, 0.0))
    for i in range(nth):
        tris.append((c_top, idx(nz, i), idx(nz, i + 1)))
        tris.append((c_bot, idx(0, i + 1), idx(0, i)))
    pts = np.array(pts); tris = np.array(tris, int)
    pts0, con0, off0, pd0, cd0 = read_vtp(orig_vessel_path)
    p0 = pd0['p'].ravel()
    p_syn = np.empty(len(pts))
    for i, pt in enumerate(pts):
        d2 = ((pts0 - pt) ** 2).sum(axis=1)
        p_syn[i] = p0[int(d2.argmin())]
    write_vtp(outpath, pts, tris, {'p': p_syn}, {'p': np.zeros(len(tris))})
    print(f'{cfg}: smooth can r=33 cylinder ({len(pts)} pts, {len(tris)} tris) -> {outpath}')


def main():
    for cfg in ('deployed', 'stowed', 'fin'):
        bdir = f'cases/{cfg}/VTK/{cfg}_300/boundary'
        odir = f'cases/{cfg}/VTK/{cfg}_300/boundary_clean'
        os.makedirs(odir, exist_ok=True)
        for patch in ('vessel', 'fin'):
            f = os.path.join(bdir, patch + '.vtp')
            if not os.path.exists(f) or os.path.getsize(f) < 500:
                continue
            filter_patch(cfg, patch, f, os.path.join(odir, patch + '.vtp'))
        if cfg in ('deployed', 'stowed'):
            build_smooth_can(cfg, os.path.join(bdir, 'vessel.vtp'), os.path.join(odir, 'vessel.vtp'))


if __name__ == '__main__':
    main()
