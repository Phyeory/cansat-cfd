"""Test: build domain (v2 geometry) + removeAllDuplicates + surface & 3D mesh.
usage: ./gpy dt3.py CONFIG [surface_algo=1] [algo3d=1]
"""
import gmsh, sys, time, math
cfg = sys.argv[1]
salgo = int(sys.argv[2]) if len(sys.argv) > 2 else 1
a3d = int(sys.argv[3]) if len(sys.argv) > 3 else 1
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add(cfg)
AX, AY, ZB = 36.839, 27.485, 34.641

if cfg in ('deployed', 'stowed'):
    src = 'cad/deployed.step' if cfg == 'deployed' else '/home/KernelPanic/Downloads/curvedFinAssy.step'
    gmsh.model.occ.importShapes(src); gmsh.model.occ.synchronize()
    vol_of = {}
    for d, t in gmsh.model.getEntities(3):
        vol_of[t] = gmsh.model.occ.getMass(d, t)
    body_t = max(vol_of, key=lambda k: vol_of[k])
    fin_ts = [t for t, v in vol_of.items() if abs(v - 5088) < 100]
    servo_t = [t for t, v in vol_of.items() if abs(v - 3085) < 100][0]
    gmsh.model.occ.translate(gmsh.model.getEntities(3), AX, -AY, -ZB)
    gmsh.model.occ.synchronize()
    if cfg == 'deployed':
        cyl = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 103.06, 31.0)
        gmsh.model.occ.synchronize()
        body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
        cutters = [body[0][1]] + fin_ts + [servo_t]
    else:
        cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
        gmsh.model.occ.synchronize()
        body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
        cap = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 1.71, 33.0)
        gmsh.model.occ.synchronize()
        cutters = [body[0][1], cap] + fin_ts + [servo_t]
else:
    gmsh.model.occ.importShapes('/home/KernelPanic/Downloads/CurvedFin1.step'); gmsh.model.occ.synchronize()
    fin_t = gmsh.model.getEntities(3)[0][1]
    com = gmsh.model.occ.getCenterOfMass(3, fin_t)
    dx = 0.0 - com[0]; dy = 29.62 - com[1]; dz = 26.2 - 27.2
    gmsh.model.occ.translate([(3, fin_t)], dx, dy, dz); gmsh.model.occ.synchronize()
    cutters = [fin_t]

box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
cur = [(3, box)]
for tg in cutters:
    cur, _ = gmsh.model.occ.cut(cur, [(3, tg)], removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
ns0 = len(gmsh.model.getEntities(2))
print('after cuts: nsurf', ns0, 't=%.1f' % (time.time()-t0), flush=True)
gmsh.model.occ.removeAllDuplicates()
gmsh.model.occ.synchronize()
ns1 = len(gmsh.model.getEntities(2))
print('after removeAllDuplicates: nsurf', ns1, '(removed %d)' % (ns0-ns1), 't=%.1f' % (time.time()-t0), flush=True)
vols = gmsh.model.getEntities(3)
print('vols', vols, flush=True)

gmsh.option.setNumber('Mesh.Algorithm', salgo)
gmsh.option.setNumber('Mesh.Algorithm3D', a3d)
gmsh.option.setNumber('Mesh.MeshSizeMax', 12.0)
gmsh.option.setNumber('Mesh.MeshSizeMin', 0.6)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20)
print('surface mesh (algo %d) ...' % salgo, flush=True)
try:
    gmsh.model.mesh.generate(2)
    print('surface mesh OK nodes', len(gmsh.model.mesh.getNodes()[0]), 't=%.1f' % (time.time()-t0), flush=True)
except Exception as e:
    print('SURFACE FAILED:', str(e)[:400], flush=True); gmsh.finalize(); sys.exit(1)
print('volume mesh (algo3d %d) ...' % a3d, flush=True)
try:
    gmsh.model.mesh.generate(3)
    print('VOLUME MESH OK nodes', len(gmsh.model.mesh.getNodes()[0]), 't=%.1f' % (time.time()-t0), flush=True)
    gmsh.write('meshes/dt3_%s.msh' % cfg)
    print('wrote dt3_%s.msh' % cfg, flush=True)
except Exception as e:
    print('VOLUME FAILED:', str(e)[:400], flush=True)
gmsh.finalize()
print('DONE dt3', cfg)
