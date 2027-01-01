"""Test: fuse all cutters into one solid first, then single box cut, then mesh.
usage: ./gpy dt4.py CONFIG [salgo=1] [a3d=1]
"""
import gmsh, sys, time
cfg = sys.argv[1]
salgo = int(sys.argv[2]) if len(sys.argv) > 2 else 1
a3d = int(sys.argv[3]) if len(sys.argv) > 3 else 1
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add(cfg)
AX, AY, ZB = 36.839, 27.485, 34.641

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
else:
    cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
gmsh.model.occ.synchronize()
body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
print('body fused', body, 't=%.1f' % (time.time()-t0), flush=True)

# fuse all cutters pairwise into ONE solid
cur = body
tools = fin_ts + [servo_t]
for tg in tools:
    cur, _ = gmsh.model.occ.fuse(cur, [(3, tg)])
    gmsh.model.occ.synchronize()
    print('fused cutter', tg, '->', cur, 't=%.1f' % (time.time()-t0), flush=True)
cutter = cur
print('fused cutter solid(s):', cutter, flush=True)

box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
fluid, _ = gmsh.model.occ.cut([(3, box)], cutter, removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
print('fluid', fluid, 'nsurf', len(gmsh.model.getEntities(2)), 't=%.1f' % (time.time()-t0), flush=True)

gmsh.option.setNumber('Mesh.Algorithm', salgo)
gmsh.option.setNumber('Mesh.Algorithm3D', a3d)
gmsh.option.setNumber('Mesh.MeshSizeMax', 12.0)
gmsh.option.setNumber('Mesh.MeshSizeMin', 0.6)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20)
try:
    gmsh.model.mesh.generate(2)
    print('surface OK nodes', len(gmsh.model.mesh.getNodes()[0]), 't=%.1f' % (time.time()-t0), flush=True)
except Exception as e:
    print('SURFACE FAILED:', str(e)[:200], flush=True); gmsh.finalize(); sys.exit(1)
try:
    gmsh.model.mesh.generate(3)
    print('VOLUME OK nodes', len(gmsh.model.mesh.getNodes()[0]), 't=%.1f' % (time.time()-t0), flush=True)
    gmsh.write('meshes/dt4_%s.msh' % cfg)
    print('wrote dt4_%s.msh' % cfg, flush=True)
except Exception as e:
    print('VOLUME FAILED:', str(e)[:200], 't=%.1f' % (time.time()-t0), flush=True)
gmsh.finalize()
print('DONE dt4', cfg)
