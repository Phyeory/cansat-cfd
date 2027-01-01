import gmsh, sys
gmsh.initialize()
gmsh.option.setNumber('General.Terminal', 1)
gmsh.model.add('a')
gmsh.model.occ.importShapes(sys.argv[1])
gmsh.model.occ.synchronize()
vols = gmsh.model.getEntities(3)
print('nvol', len(vols), 'nsurf', len(gmsh.model.getEntities(2)), 'ncurve', len(gmsh.model.getEntities(1)))
for d, t in vols:
    bb = gmsh.model.getBoundingBox(d, t)
    m = gmsh.model.occ.getMass(d, t)
    print(f'vol {t}: x[{bb[0]:.2f},{bb[1]:.2f}] y[{bb[2]:.2f},{bb[3]:.2f}] z[{bb[4]:.2f},{bb[5]:.2f}]  mass={m:.0f}')
gmsh.finalize()
