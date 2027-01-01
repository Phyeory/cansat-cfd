import gmsh, sys, math, time
STEP = sys.argv[1]
X0, Y0 = -0.036839, 0.027485
PX0, PX1 = X0-0.40, X0+0.40
PY0, PY1 = Y0-0.40, Y0+0.40
Z0, Z1 = -0.25, 0.75
t0=time.time()
gmsh.initialize()
gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.option.setString('Geometry.OCCTargetUnit','M')
gmsh.model.occ.importShapes(STEP)
gmsh.model.occ.synchronize()
vols = gmsh.model.getEntities(3)
print('imported vols', len(vols), 't=%.1f'%(time.time()-t0))
pass
gmsh.model.occ.synchronize()
box = gmsh.model.occ.addBox(PX0, PY0, Z0, PX1-PX0, PY1-PY0, Z1-Z0)
fluid, _ = gmsh.model.occ.cut([(3, box)], vols, removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
print('fluid vols', fluid, 't=%.1f'%(time.time()-t0))
for d, t in fluid:
    bb = gmsh.model.getBoundingBox(d, t); m = gmsh.model.occ.getMass(d, t)
    print(f'  vol {t}: bb=({bb[0]:.3f},{bb[1]:.3f},{bb[2]:.3f} -> {bb[3]:.3f},{bb[4]:.3f},{bb[5]:.3f}) V={m:.6f} m3')
surfs = gmsh.model.getEntities(2)
print('n surfaces', len(surfs), 't=%.1f'%(time.time()-t0))
# surface areas:
areas = []
for d,t in surfs:
    try:
        a = gmsh.model.occ.getMass(d, t)
    except Exception as e:
        a = -1
    areas.append((t, a))
print('sum area', sum(a for _,a in areas))
areas.sort(key=lambda x:-x[1])
print('largest 12:', [(t, round(a,4)) for t,a in areas[:12]])
gmsh.finalize()
