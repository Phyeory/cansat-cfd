import gmsh, sys
gmsh.initialize()
gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('a')
gmsh.model.occ.importShapes(sys.argv[1])
gmsh.model.occ.synchronize()
vols = gmsh.model.getEntities(3)
print('nvol', len(vols), 'nsurf', len(gmsh.model.getEntities(2)))
for d, t in vols:
    com = gmsh.model.occ.getCenterOfMass(d, t)
    m = gmsh.model.occ.getMass(d, t)
    print(f'vol {t}: COM=({com[0]:.2f},{com[1]:.2f},{com[2]:.2f}) mass={m:.0f} voltype={gmsh.model.getType(d,t)}')
gmsh.finalize()
