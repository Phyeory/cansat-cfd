"""Diagnostic: build the CFD domain for a config, then test 2D surface meshing.

usage: ./gpy dtest.py CONFIG VARIANT ALGO MAX
  CONFIG  deployed | stowed | fin
  VARIANT v1 (cap r33 + fill cyl) | v2 (fill cyl to z=0, no cap) | v3 (cap r32.2)
  ALGO    gmsh surface algorithm: 1=MeshAdapt, 2=Auto, 5=Delaunay, 6=Frontal-Delaunay
  MAX     MeshSizeMax (mm)
Prints which cutter is involved when meshing fails, and surface ids.
"""
import gmsh, sys, time, math

cfg = sys.argv[1]; variant = sys.argv[2]
algo = int(sys.argv[3]) if len(sys.argv) > 3 else 6
msmax = float(sys.argv[4]) if len(sys.argv) > 4 else 12.0
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')

if cfg in ('deployed', 'stowed'):
    src = 'cad/deployed.step' if cfg == 'deployed' else '/home/KernelPanic/Downloads/curvedFinAssy.step'
    gmsh.model.occ.importShapes(src); gmsh.model.occ.synchronize()
    vol_of = {}
    for d, t in gmsh.model.getEntities(3):
        vol_of[t] = gmsh.model.occ.getMass(d, t)
    body_t = max(vol_of, key=lambda k: vol_of[k])
    fin_ts = [t for t, v in vol_of.items() if abs(v - 5088) < 100]
    servo_t = [t for t, v in vol_of.items() if abs(v - 3085) < 100][0]
    print('body', body_t, 'fins', fin_ts, 'servo', servo_t, flush=True)
    gmsh.model.occ.translate(gmsh.model.getEntities(3), 36.839, -27.485, -34.641)
    gmsh.model.occ.synchronize()
    if variant == 'v2':
        cyl = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 103.06, 31.0)
        gmsh.model.occ.synchronize()
        body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
        cutters = [body[0][1]] + fin_ts + [servo_t]
    elif variant == 'v3':
        cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
        gmsh.model.occ.synchronize()
        body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
        cap = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 1.71, 32.2)
        gmsh.model.occ.synchronize()
        cutters = [body[0][1], cap] + fin_ts + [servo_t]
    else:
        cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
        gmsh.model.occ.synchronize()
        body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
        cap = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 1.71, 33.0)
        gmsh.model.occ.synchronize()
        cutters = [body[0][1], cap] + fin_ts + [servo_t]
else:  # single fin
    gmsh.model.occ.importShapes('/home/KernelPanic/Downloads/CurvedFin1.step')
    gmsh.model.occ.synchronize()
    fin_t = gmsh.model.getEntities(3)[0][1]
    com = gmsh.model.occ.getCenterOfMass(3, fin_t)
    print('fin vol', fin_t, 'mass', gmsh.model.occ.getMass(3, fin_t), 'com', com, flush=True)
    # hinge bore (local): y=29.619, z=27.2 ; place hinge at r=29.62 from can axis, z=26.2
    dx = 29.62 - com[1]          # fin radial direction = local +y (to can axis side)
    dy = -com[0]
    dz = 26.2 - 27.2
    gmsh.model.occ.translate([(3, fin_t)], dx, dy, dz)
    gmsh.model.occ.synchronize()
    cutters = [fin_t]

box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
cur = [(3, box)]
for tg in cutters:
    cur, _ = gmsh.model.occ.cut(cur, [(3, tg)], removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
    print('cut vol', tg, '->', cur, 'nsurf', len(gmsh.model.getEntities(2)),
          't=%.1f' % (time.time() - t0), flush=True)

print('variant', variant, 'fluid', cur, 't=%.1f' % (time.time() - t0), flush=True)
# dump suspect surfaces: tiny area or many boundary curves
info = []
for d, t in gmsh.model.getEntities(2):
    a = gmsh.model.occ.getMass(d, t)
    typ = gmsh.model.getType(d, t)
    info.append((a, t, typ))
info.sort()
print('smallest surfaces:', [(t, round(a, 4), ty) for a, t, ty in info[:8]], flush=True)
print('largest surfaces:', [(t, round(a, 1), ty) for a, t, ty in info[-6:]], flush=True)

gmsh.option.setNumber('Mesh.Algorithm', algo)
gmsh.option.setNumber('Mesh.MeshSizeMax', msmax)
gmsh.option.setNumber('Mesh.MeshSizeMin', 0.6)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20)
print('surface meshing algo', algo, 'max', msmax, 't=%.1f' % (time.time() - t0), flush=True)
try:
    gmsh.model.mesh.generate(2)
    nt = gmsh.model.mesh.getNodes()
    print('SURFACE MESH OK nodes', len(nt[0]), 't=%.1f' % (time.time() - t0), flush=True)
except Exception as e:
    print('SURFACE MESH FAILED:', e, 't=%.1f' % (time.time() - t0), flush=True)
gmsh.finalize()
print('DONE', cfg, variant)
