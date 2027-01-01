import gmsh, sys, time
cfg = sys.argv[1]; mode = sys.argv[2]
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
src = 'cad/deployed.step' if cfg == 'deployed' else '/home/KernelPanic/Downloads/curvedFinAssy.step'
gmsh.model.occ.importShapes(src); gmsh.model.occ.synchronize()
vol_of = {}
for d, t in gmsh.model.getEntities(3):
    vol_of[t] = gmsh.model.occ.getMass(d, t)
body_t = max(vol_of, key=lambda k: vol_of[k])
fin_ts = [t for t, v in vol_of.items() if abs(v - 5088) < 100]
servo_t = [t for t, v in vol_of.items() if abs(v - 3085) < 100][0]
gmsh.model.occ.translate(gmsh.model.getEntities(3), 36.839, -27.485, -34.641)
gmsh.model.occ.synchronize()
cyl = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 103.06, 31.0)
gmsh.model.occ.synchronize()
body, _ = gmsh.model.occ.fuse([(3, body_t)], [(3, cyl)]); gmsh.model.occ.synchronize()
cutters = [body[0][1]] + fin_ts + [servo_t]
box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
cur = [(3, box)]
for tg in cutters:
    cur, _ = gmsh.model.occ.cut(cur, [(3, tg)], removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
print('fluid', cur, 'nsurf', len(gmsh.model.getEntities(2)), 't=%.1f' % (time.time()-t0), flush=True)
gmsh.model.occ.synchronize()
if mode == 'heal_open':
    sfs = gmsh.model.getBoundary([(3, cur[0][1])])
    print('healing surfaces of fluid vol...', flush=True)
    gmsh.model.occ.healShapes(sfs, 1e-5, True, True, True, True, True)
    gmsh.model.occ.synchronize()
    print('healed -> vols', gmsh.model.getEntities(3), 'nsurf', len(gmsh.model.getEntities(2)), flush=True)
    sfs2 = gmsh.model.getBoundary([(3, cur[0][1])]) if gmsh.model.getEntities(3) else []
    print('fluid surf after heal:', len(sfs2), flush=True)
elif mode == 'heal_all':
    gmsh.model.occ.healShapes(gmsh.model.getEntities(3), 1e-5, True, True, True, True, True)
    gmsh.model.occ.synchronize()
    print('healed -> vols', gmsh.model.getEntities(3), 'nsurf', len(gmsh.model.getEntities(2)), flush=True)
elif mode == 'none':
    pass
gmsh.option.setNumber('Mesh.Algorithm', int(sys.argv[3]) if len(sys.argv) > 3 else 6)
gmsh.option.setNumber('Mesh.Algorithm3D', int(sys.argv[4]) if len(sys.argv) > 4 else 10)
gmsh.option.setNumber('Mesh.MeshSizeMax', 12.0)
gmsh.option.setNumber('Mesh.MeshSizeMin', 0.6)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20)
print('meshing 3D t=%.1f' % (time.time()-t0), flush=True)
try:
    gmsh.model.mesh.generate(3)
    nt = gmsh.model.mesh.getNodes()
    print('MESH OK nodes', len(nt[0]), 't=%.1f' % (time.time()-t0), flush=True)
    gmsh.write('healtest_' + cfg + '_' + mode + '.msh')
except Exception as e:
    print('MESH FAILED:', str(e)[:300], 't=%.1f' % (time.time()-t0), flush=True)
gmsh.finalize()
print('DONE', mode)
