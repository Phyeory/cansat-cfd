import gmsh, sys, time
t0=time.time()
mode = sys.argv[1]
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes('cad/deployed.step')
gmsh.model.occ.synchronize()
# keep only vol 10
others = [(3,t) for d,t in gmsh.model.getEntities(3) if t != 10]
gmsh.model.occ.remove(others, recursive=True)
gmsh.model.occ.synchronize()
print('kept', gmsh.model.getEntities(3), flush=True)
if mode == 'heal':
    gmsh.model.occ.healShapes([(3,10)], 1e-6, True, True, True, False, False)
    gmsh.model.occ.synchronize()
    print('healed ->', gmsh.model.getEntities(3), flush=True)
gmsh.write('v10_%s.step' % mode)
print('exported v10_%s.step t=%.1f' % (mode, time.time()-t0), flush=True)
gmsh.finalize()
