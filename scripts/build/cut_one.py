import gmsh, sys, time
k = int(sys.argv[1])
t0=time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes(sys.argv[2] if len(sys.argv)>2 else 'cad/deployed.step')
gmsh.model.occ.synchronize()
X0, Y0 = -36.839, 27.485
box = gmsh.model.occ.addBox(X0-400, Y0-400, -250, 800, 800, 1000)
cur, _ = gmsh.model.occ.cut([(3, box)], [(3, k)], removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
out = []
for d,t in gmsh.model.getEntities(3):
    m = gmsh.model.occ.getMass(d,t); bb=gmsh.model.getBoundingBox(d,t)
    out.append((t, round(m,0), [round(x,1) for x in bb]))
print('vol', k, 'OK t=%.1f'%(time.time()-t0), out)
gmsh.finalize()
