import gmsh, time, sys
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('t')
gmsh.model.occ.importShapes('cad/deployed.step'); gmsh.model.occ.synchronize()
print('imported vols', gmsh.model.getEntities(3), 't=%.1f'%(time.time()-t0), flush=True)
# translate: can axis -> z-axis, can bottom (z=34.641) -> 0
gmsh.model.occ.translate(gmsh.model.getEntities(3), 36.839, -27.485, -34.641)
gmsh.model.occ.synchronize()
# fill cylinder inside body shell (vol 8), r=31, z in [1.66, 103.06]
cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
gmsh.model.occ.synchronize()
body, _ = gmsh.model.occ.fuse([(3, 8)], [(3, cyl)])
gmsh.model.occ.synchronize()
print('fused body', body, 't=%.1f'%(time.time()-t0), flush=True)
# cap cylinder replacing vol 9 (r33 disk z[0,1.71])
cap = gmsh.model.occ.addCylinder(0, 0, 0.0, 0, 0, 1.71, 33.0)
gmsh.model.occ.synchronize()
finbb = {}
for tg in (1, 2, 3, 4):
    finbb[tg] = gmsh.model.getBoundingBox(3, tg)
print('fin bboxes recorded', flush=True)
box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
cur = [(3, box)]
seq = [('body', body[0][1]), ('cap', cap), ('fin1', 1), ('fin2', 2), ('fin3', 3), ('fin4', 4), ('servo', 6)]
for name, tg in seq:
    cur, _ = gmsh.model.occ.cut(cur, [(3, tg)], removeObject=False, removeTool=False)
    gmsh.model.occ.synchronize()
    print('cut', name, '->', cur, 't=%.1f'%(time.time()-t0), flush=True)
for d, t in gmsh.model.getEntities(3):
    bb = gmsh.model.getBoundingBox(d, t); m = gmsh.model.occ.getMass(d, t)
    print(f'vol {t}: V={m:.4e} bb={[round(x,1) for x in bb]}', flush=True)
print('nsurf', len(gmsh.model.getEntities(2)), 'ncurve', len(gmsh.model.getEntities(1)))
gmsh.finalize()
print('DONE')
