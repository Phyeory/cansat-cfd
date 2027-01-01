import gmsh, sys, time
k = int(sys.argv[1]); mode = sys.argv[2]
t0=time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes('cad/deployed.step')
gmsh.model.occ.synchronize()
X0, Y0 = -36.839, 27.485
box = gmsh.model.occ.addBox(X0-400, Y0-400, -250, 800, 800, 1000)
tk = (3, k)
if mode == 'heal_noSolid':
    gmsh.model.occ.healShapes([tk], 1e-6, True, True, True, False, False)
    gmsh.model.occ.synchronize()
    print('after heal vols', gmsh.model.getEntities(3), flush=True)
    cur, _ = gmsh.model.occ.cut([(3, box)], [(3,k)], removeObject=True, removeTool=True)
elif mode == 'heal_tol':
    gmsh.model.occ.healShapes([tk], 1e-4)
    gmsh.model.occ.synchronize()
    print('after heal vols', gmsh.model.getEntities(3), flush=True)
    cur, _ = gmsh.model.occ.cut([(3, box)], [(3,k)], removeObject=True, removeTool=True)
elif mode == 'nocut_export':
    gmsh.write('healed_%d.step' % k)
    print('exported'); sys.exit(0)
elif mode == 'autofix0':
    gmsh.option.setNumber('Geometry.OCCAutoFix', 0)
    cur, _ = gmsh.model.occ.cut([(3, box)], [(3,k)], removeObject=True, removeTool=True)
gmsh.model.occ.synchronize()
print('mode', mode, 'vol', k, 'OK t=%.1f'%(time.time()-t0), [(d,t,round(gmsh.model.occ.getMass(d,t),0)) for d,t in gmsh.model.getEntities(3)], flush=True)
gmsh.finalize()
