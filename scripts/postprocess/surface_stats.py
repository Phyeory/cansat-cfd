"""Pressure statistics and centre of pressure from foamToVTK boundary patches.

usage: ./scripts/gpy scripts/postprocess/surface_stats.py CONFIG TIME
  reads cases/<cfg>/VTK/<cfg>_<time>/boundary/{vessel,fin,servo}.vtp (ASCII VTK XML)
Prints: pressure force vector (should match force.dat pressure_*), max/min p
locations, centre of pressure.  Writes results/surface_<cfg>.json.

Conventions verified against OpenFOAM force.dat: F = +rho * sum(p * n * A) with the
patch normals n as written by foamToVTK (n = vertex-order normal); p is kinematic
(m^2/s^2) so multiply by rho = 1.225 for newtons.
"""
import sys, os, json
import numpy as np
import xml.etree.ElementTree as ET

cfg, tlab = sys.argv[1], sys.argv[2]
bdir = f'cases/{cfg}/VTK/{cfg}_{tlab}/boundary'
walls = ['fin'] if cfg == 'fin' else ['vessel', 'fin', 'servo']
U = 20.0
RHO = 1.225
q_kin = 0.5 * U * U            # 200 m²/s² — Cp = p / q_kin

def read_patch(path):
    root = ET.parse(path).getroot()
    piece = root.find('.//Piece')
    points = None; con = off = None; pd = {}; cd = {}
    for sec in piece:
        if sec.tag == 'Points':
            for da in sec.findall('DataArray'):
                points = np.array((da.text or '').split(), float).reshape(-1, 3)
        elif sec.tag == 'Polys':
            for da in sec.findall('DataArray'):
                nm = da.get('Name', '')
                if nm == 'connectivity':
                    con = np.array((da.text or '').split(), int)
                elif nm == 'offsets':
                    off = np.array((da.text or '').split(), int)
        elif sec.tag == 'CellData':
            for da in sec.findall('DataArray'):
                nm = da.get('Name', '') or ''
                v = np.array((da.text or '').split(), float)
                if v.size: cd[nm] = v
    return points, con, off, cd

def patch_stats(path):
    points, con, off, cd = read_patch(path)
    if points is None or con is None or off is None or 'p' not in cd:
        return None
    p = cd['p']                      # per polygon (cell data)
    F = np.zeros(3); M = np.zeros(3); area_tot = 0.0; zsum = 0.0
    cents = np.zeros((len(off), 3)); poly_p = p
    start = 0
    for k, o in enumerate(off):
        idx = con[start:o]; start = o
        if len(idx) < 3:
            continue
        v0 = points[idx[0]]
        for i in range(1, len(idx) - 1):
            v1 = points[idx[i]]; v2 = points[idx[i + 1]]
            cr = np.cross(v1 - v0, v2 - v0)
            a2 = np.linalg.norm(cr)
            if a2 == 0:
                continue
            n = cr / a2
            area = 0.5 * a2
            df = RHO * p[k] * n * area        # pressure force ON the body (+ convention)
            F += df
            cen = (v0 + v1 + v2) / 3.0
            cents[k] = cen
            M += np.cross(cen, df)
            zsum += cen[2] * df[2]
            area_tot += area
    return dict(area_mm2=area_tot * 1e6, p=p, cents=cents, F=F, M=M, zsum=zsum)

res = {}
F_tot = np.zeros(3); M_tot = np.zeros(3); area_tot = 0.0; zsum_tot = 0.0
all_p = []; all_c = []
for w in walls:
    f = os.path.join(bdir, w + '.vtp')
    if not os.path.exists(f) or os.path.getsize(f) < 500:
        continue
    st = patch_stats(f)
    if st is None or st['p'].size == 0:
        continue
    F_tot += st['F']; M_tot += st['M']; area_tot += st['area_mm2']; zsum_tot += st['zsum']
    all_p.append(st['p']); all_c.append(st['cents'])
    res[w] = dict(area_mm2=round(st['area_mm2'], 1),
                  F_pressure_N=[round(float(x), 4) for x in st['F']],
                  p_min=float(st['p'].min()), p_max=float(st['p'].max()), nfaces=int(st['p'].size))
    print(f'{w:7s} area {st["area_mm2"]:8.1f} mm²  p [{st["p"].min():8.1f}, {st["p"].max():8.1f}] m²/s²  '
          f'Fp = ({st["F"][0]:+.3f}, {st["F"][1]:+.3f}, {st["F"][2]:+.3f}) N')

if all_p:
    p = np.concatenate(all_p); cents = np.concatenate(all_c)
    cp = p / q_kin
    imax = int(np.argmax(p)); imin = int(np.argmin(p))
    Fz = F_tot[2]
    x_cp = -M_tot[1] / Fz if abs(Fz) > 1e-9 else float('nan')
    y_cp = M_tot[0] / Fz if abs(Fz) > 1e-9 else float('nan')
    z_cp = zsum_tot / Fz if abs(Fz) > 1e-9 else float('nan')
    res['_summary'] = dict(F_pressure_N=[float(x) for x in F_tot], M_pressure_Nm=[float(x) for x in M_tot],
                           area_mm2=area_tot, p_max=float(p.max()), p_min=float(p.min()),
                           Cp_max=float(cp.max()), Cp_min=float(cp.min()),
                           p_max_at_mm=[float(x) * 1000 for x in cents[imax]],
                           p_min_at_mm=[float(x) * 1000 for x in cents[imin]],
                           Cp_xy_mm=[float(x_cp) * 1000, float(y_cp) * 1000], Cp_z_mm=float(z_cp) * 1000)
    print(f'\nTOTAL pressure force = ({F_tot[0]:+.3f}, {F_tot[1]:+.3f}, {F_tot[2]:+.3f}) N   (Fz = pressure drag)')
    print(f'wetted area = {area_tot:.0f} mm²')
    print(f'max p = {p.max():.1f} m²/s² (Cp = {cp.max():+.3f}) at ({cents[imax][0]*1000:+.1f}, {cents[imax][1]*1000:+.1f}, {cents[imax][2]*1000:+.1f}) mm')
    print(f'min p = {p.min():.1f} m²/s² (Cp = {cp.min():+.3f}) at ({cents[imin][0]*1000:+.1f}, {cents[imin][1]*1000:+.1f}, {cents[imin][2]*1000:+.1f}) mm')
    print(f'centre of pressure: x = {x_cp*1000:+.2f} mm, y = {y_cp*1000:+.2f} mm, z = {z_cp*1000:.1f} mm above can bottom')
    print('pressure moment about (0,0,0):', [float(x) for x in M_tot], 'N·m')
os.makedirs('results', exist_ok=True)
with open(f'results/surface_{cfg}.json', 'w') as f:
    json.dump(res, f, indent=2)
print('wrote', f'results/surface_{cfg}.json')