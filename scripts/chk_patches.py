import gmsh, sys
cfg = sys.argv[1]
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('c'); gmsh.open(cfg + '.msh')
groups = {}
for d, g in gmsh.model.getPhysicalGroups():
    if d == 2:
        groups[g] = (gmsh.model.getPhysicalName(d, g), set(gmsh.model.getEntitiesForPhysicalGroup(d, g)))
print('--- boundary-plane surfaces (z=-685 bottom / z=415 top) ---')
for d, t in gmsh.model.getEntities(2):
    xmin,xmax,ymin,ymax,zmin,zmax = gmsh.model.getBoundingBox(2, t)
    if abs(zmin+685)<0.01 or abs(zmax-415)<0.01 or abs(xmin+350)<0.01 or abs(xmax-350)<0.01 or abs(ymin+350)<0.01 or abs(ymax-350)<0.01:
        names = [n for g,(n,s) in groups.items() if t in s]
        print(f'  surf {t}: z[{zmin:.1f},{zmax:.1f}] x[{xmin:.0f},{xmax:.0f}] y[{ymin:.0f},{ymax:.0f}] -> {names or "UNASSIGNED"}')
gmsh.finalize()
