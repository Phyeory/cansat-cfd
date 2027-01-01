import gmsh, sys, time
t0=time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes(sys.argv[1])
gmsh.model.occ.synchronize()
vols = gmsh.model.getEntities(3)
X0, Y0 = -36.839, 27.485
box = gmsh.model.occ.addBox(X0-400, Y0-400, -250, 800, 800, 1000)
cur, _ = gmsh.model.occ.cut([(3, box)], vols, removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
print('OK', sys.argv[1], [(t, round(gmsh.model.occ.getMass(d,t),0)) for d,t in gmsh.model.getEntities(3)], 't=%.1f'%(time.time()-t0), flush=True)
gmsh.finalize()
