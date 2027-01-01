import gmsh, time, sys
t0 = time.time(); mode = sys.argv[1]
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('d'); gmsh.model.occ.importShapes('cad/deployed.step'); gmsh.model.occ.synchronize()
gmsh.model.occ.translate(gmsh.model.getEntities(3), 36.839, -27.485, -34.641)
# keep ONLY vol 8
others = [(3,t) for d,t in gmsh.model.getEntities(3) if t != 8]
gmsh.model.occ.remove(others, recursive=True); gmsh.model.occ.synchronize()
print('kept body vol', gmsh.model.getEntities(3), flush=True)
box = gmsh.model.occ.addBox(-350, -350, -685, 700, 700, 1100)
gmsh.model.occ.synchronize()
if mode == 'direct':
    cur, _ = gmsh.model.occ.cut([(3, box)], [(3, 8)])
elif mode == 'heal_open':
    sfs = gmsh.model.getBoundary([(2, 8)])
    gmsh.model.occ.healShapes(sfs, 1e-5, True, True, True, True, True)
    gmsh.model.occ.synchronize()
    print('healed surfaces ->', gmsh.model.getEntities(3), flush=True)
    cur, _ = gmsh.model.occ.cut([(3, box)], gmsh.model.getEntities(3))
elif mode == 'fill':
    cyl = gmsh.model.occ.addCylinder(0, 0, 1.66, 0, 0, 101.4, 31.0)
    gmsh.model.occ.synchronize()
    body, _ = gmsh.model.occ.fuse([(3, 8)], [(3, cyl)])
    gmsh.model.occ.synchronize()
    print('fused ->', body, 't=%.1f'%(time.time()-t0), flush=True)
    cur, _ = gmsh.model.occ.cut([(3, box)], body)
elif mode == 'import_tess':
    # walk body surfaces, remove the largest (inner wall) surface, sew solid
    sfs = gmsh.model.getBoundary([(2, 8)])
    areas = sorted(sfs, key=lambda s: -gmsh.model.occ.getMass(*s))
    big = areas[0]
    print('largest surf', big, 'area', gmsh.model.occ.getMass(*big), flush=True)
    gmsh.model.occ.remove([big], recursive=False)
    gmsh.model.occ.synchronize()
    cur, _ = gmsh.model.occ.cut([(3, box)], gmsh.model.getEntities(3))
gmsh.model.occ.synchronize()
print('MODE', mode, 'OK t=%.1f'%(time.time()-t0), [(t, round(gmsh.model.occ.getMass(d,t),0)) for d,t in gmsh.model.getEntities(3)], flush=True)
gmsh.finalize()
