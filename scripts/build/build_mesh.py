"""Production Gmsh volume mesh for the CFD domain (mm; can axis +Z, bottom z=0).

usage: ./scripts/gpy scripts/build/build_mesh.py CONFIG   CONFIG in {deployed, stowed, fin}

Recipe (verified): import STEP -> translate (axis->origin, bottom->z=0) ->
fuse body+fill cylinder -> fuse ALL cutters into ONE solid -> single box cut
-> physical patches by surface centroid -> size fields -> MeshAdapt(1)/Delaunay(1).
Outputs CONFIG.msh (MSH 2.2) with patches: inlet outlet sides vessel fin servo.
"""
import gmsh, sys, time, math

cfg = sys.argv[1]
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add(cfg)
AX, AY, ZB = 36.839, 27.485, 34.641
XM, XP, YM, YP, ZM, ZP = -350.0, 350.0, -350.0, 350.0, -685.0, 415.0

def sync(): gmsh.model.occ.synchronize()

if cfg in ('deployed', 'stowed'):
    src = 'cad/deployed.step' if cfg == 'deployed' else '/home/KernelPanic/Downloads/curvedFinAssy.step'
    gmsh.model.occ.importShapes(src); sync()
    vol_of = {}
    for d, t in gmsh.model.getEntities(3):
        vol_of[t] = gmsh.model.occ.getMass(d, t)
    body_t = max(vol_of, key=lambda k: vol_of[k])
    fin_ts = [t for t, v in vol_of.items() if abs(v - 5088) < 100]
    servo_t = [t for t, v in vol_of.items() if abs(v - 3085) < 100][0]
    print('body', body_t, 'fins', fin_ts, 'servo', servo_t, flush=True)
    gmsh.model.occ.translate(gmsh.model.getEntities(3), AX, -AY, -ZB); sync()
    if cfg == 'deployed':
        cyl = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 103.06, 31.0)
    else:
        cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
    sync()
    body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); sync()
    cur = body
    if cfg == 'deployed':
        # deployed fins protrude: fuse them in (verified recipe)
        for tg in fin_ts + [servo_t]:
            cur, _ = gmsh.model.occ.fuse(cur, [(3, tg)]); sync()
    else:
        # STOWED: fins are wrapped flush inside the body's r33 envelope (fin band
        # r31.4-33) so they add no exterior geometry. Fusing them creates tangent-
        # coincident faces that make the 3D mesher self-intersect (PLC error), so
        # they are NOT cutters here; the outer-wall faces in the fin band are
        # tagged 'fin' below so forces are still reported separately.
        for tg in [servo_t]:
            cur, _ = gmsh.model.occ.fuse(cur, [(3, tg)]); sync()
    cutters = cur
    fin_vols = fin_ts
else:
    gmsh.model.occ.importShapes('/home/KernelPanic/Downloads/CurvedFin1.step'); sync()
    fin_t = gmsh.model.getEntities(3)[0][1]
    com = gmsh.model.occ.getCenterOfMass(3, fin_t)
    print('fin mass', gmsh.model.occ.getMass(3, fin_t), 'com', com, flush=True)
    # hinge bore at fin-local (y=29.619, z=27.2) -> placed at r=29.62, z=26.2 (deployed anchor)
    dx = 0.0 - com[0]; dy = 29.62 - com[1]; dz = 26.2 - 27.2
    gmsh.model.occ.translate([(3, fin_t)], dx, dy, dz); sync()
    cutters = [(3, fin_t)]
    fin_vols = [fin_t]

box = gmsh.model.occ.addBox(XM, YM, ZM, XP - XM, YP - YM, ZP - ZM); sync()
fluid, _ = gmsh.model.occ.cut([(3, box)], cutters, removeObject=True, removeTool=True); sync()
fluid_t = fluid[0][1]
print('fluid', fluid_t, 'nsurf', len(gmsh.model.getEntities(2)), 't=%.1f' % (time.time()-t0), flush=True)

# ---- patches by surface centroid/bbox ----
def close(a, b, tol=0.6): return abs(a - b) < tol
patches = {'inlet': [], 'outlet': [], 'sides': [], 'vessel': [], 'fin': [], 'servo': []}
for d, t in gmsh.model.getEntities(2):
    # gmsh getBoundingBox returns (xmin, ymin, zmin, xmax, ymax, zmax)
    xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(2, t)
    cx, cy, cz = 0.5*(xmin+xmax), 0.5*(ymin+ymax), 0.5*(zmin+zmax)
    r = math.hypot(cx, cy)
    if close(zmin, ZM) and close(zmax, ZM): patches['inlet'].append(t)
    elif close(zmin, ZP) and close(zmax, ZP): patches['outlet'].append(t)
    elif close(xmin, XM) and close(xmax, XM) or close(xmin, XP) and close(xmax, XP) \
         or close(ymin, YM) and close(ymax, YM) or close(ymin, YP) and close(ymax, YP):
        patches['sides'].append(t)
    elif cfg in ('deployed', 'stowed'):
        if cfg == 'deployed' and cz < 40.0 and r > 24.0:
            patches['fin'].append(t)
        elif r > 45.0 and 15.0 < cz < 80.0:
            patches['fin'].append(t)
        elif cfg == 'stowed' and r > 31.5 and 17.0 < cz < 89.0:
            patches['fin'].append(t)   # outer-wall faces within the wrapped fin band
        elif cfg == 'stowed' and r > 31.5:
            patches['vessel'].append(t)
        elif 28.0 < cz < 58.0 and cx < -5.0 and cy < 5.0 and r > 8.0:
            patches['servo'].append(t)
        else:
            patches['vessel'].append(t)
    else:
        patches['fin'].append(t)
for k, v in patches.items():
    if v:
        gmsh.model.addPhysicalGroup(2, v, name=k)
        print('patch', k, len(v), flush=True)
gmsh.model.addPhysicalGroup(3, [fluid_t], name='fluid')
gmsh.option.setNumber('Mesh.MshFileVersion', 2.2)
gmsh.option.setNumber('Mesh.Algorithm', 1)     # MeshAdapt
gmsh.option.setNumber('Mesh.Algorithm3D', 1)   # Delaunay
gmsh.option.setNumber('Mesh.MeshSizeMax', 16.0)
# 1.5 mm size floor (sub-mm CAD features still force smaller cells; those are
# removed afterwards in OpenFOAM by a cell-volume threshold).
gmsh.option.setNumber('Mesh.MeshSizeMin', 1.5)
# 40 elements per 2*pi: ~5 mm on the O66 body, proportionally finer on small radii.
# No size field: a +-100 mm box at 2.5 mm gave 2.7M cells (too much for 7.5 GB RAM).
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 40)
print('meshing t=%.1f' % (time.time()-t0), flush=True)
gmsh.model.mesh.generate(3)
print('meshed nodes', len(gmsh.model.mesh.getNodes()[0]), 't=%.1f' % (time.time()-t0), flush=True)
gmsh.write('meshes/' + cfg + '.msh')
print('wrote', 'meshes/' + cfg + '.msh', 't=%.1f' % (time.time()-t0), flush=True)
gmsh.finalize()
print('DONE', cfg)
