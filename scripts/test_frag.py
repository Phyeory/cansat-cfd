import gmsh, sys, time
STEP = sys.argv[1]; mode = sys.argv[2]
t0=time.time()
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d')
gmsh.model.occ.importShapes(STEP)
gmsh.model.occ.synchronize()
X0, Y0 = -36.839, 27.485
box = gmsh.model.occ.addBox(X0-400, Y0-400, -250, 800, 800, 1000)
vols = [(3,k) for k in range(1,11)]
if mode == 'fragment':
    out, omap = gmsh.model.occ.fragment([(3, box)], vols)
    print('fragment done t=%.1f'%(time.time()-t0), 'n out', len(out))
elif mode == 'heal':
    print('heal t=%.1f'%(time.time()-t0), flush=True)
    gmsh.model.occ.healShapes(vols)
    gmsh.model.occ.synchronize()
    print('healed', len(gmsh.model.getEntities(3)), flush=True)
    out, _ = gmsh.model.occ.cut([(3, box)], gmsh.model.getEntities(3), removeObject=True, removeTool=True)
    print('cut after heal done t=%.1f'%(time.time()-t0), out)
elif mode == 'fuse':
    fv, _ = gmsh.model.occ.fuse(vols[:1], vols[1:])
    print('fused', fv, 't=%.1f'%(time.time()-t0))
    out, _ = gmsh.model.occ.cut([(3, box)], fv)
    print('cut after fuse', out, 't=%.1f'%(time.time()-t0))
gmsh.model.occ.synchronize()
for d,t in gmsh.model.getEntities(3):
    m = gmsh.model.occ.getMass(d,t)
    print('  vol',t, round(m,1))
gmsh.finalize(); print('DONE')
