import gmsh, sys, time
t0=time.time()
mode = sys.argv[1]
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes('cad/v10_raw.step')
gmsh.model.occ.synchronize()
if mode == 'translate':
    gmsh.model.occ.translate([(3,1)], 0.01, 0.01, 0.01)
elif mode == 'scale':
    gmsh.model.occ.dilate([(3,1)], -36.8, 27.5, 70.5, 1.0001, 1.0001, 1.0001)
elif mode == 'rotate':
    gmsh.model.occ.rotate([(3,1)], -36.8, 27.5, 70.5, 0, 0, 1, 1e-4)
gmsh.model.occ.synchronize()
X0, Y0 = -36.839, 27.485
box = gmsh.model.occ.addBox(X0-400, Y0-400, -250, 800, 800, 1000)
cur, _ = gmsh.model.occ.cut([(3, box)], [(3,1)], removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
print('OK', mode, [(t, round(gmsh.model.occ.getMass(d,t),0)) for d,t in gmsh.model.getEntities(3)], 't=%.1f'%(time.time()-t0), flush=True)
gmsh.finalize()
