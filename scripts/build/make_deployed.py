"""Build the deployed-fin CanSat STEP: rotate the 4 fin solids 90 deg about their hinge axes
(fins swing from the stowed wrap position to horizontal, pointing radially outward = 'fins fully down')."""
import gmsh, math, sys

STEP_IN = '/home/KernelPanic/Downloads/curvedFinAssy.step'
OUT_STEP = sys.argv[1] if len(sys.argv) > 1 else 'cad/deployed.step'
AX, AY = -36.838841, 27.484702          # can axis (mm)
ZH = 56.841                             # hinge line height (mm)
HINGE = {                               # angle-sector -> (point, axis dir, rotation angle deg)
    0:   ((-7.220, 0.0, ZH), (0, 1, 0), +90.0),    # E fin
    90:  ((0.0, 57.104, ZH), (1, 0, 0), -90.0),    # N fin
    180: ((-66.458, 0.0, ZH), (0, 1, 0), -90.0),   # W fin
    -90: ((0.0, -2.134, ZH), (1, 0, 0), +90.0),    # S fin
}

gmsh.initialize()
gmsh.option.setNumber('General.Terminal', 0)
gmsh.model.add('assy')
gmsh.model.occ.importShapes(STEP_IN)
gmsh.model.occ.synchronize()

fins = {}
for d, t in gmsh.model.getEntities(3):
    m = gmsh.model.occ.getMass(d, t)
    if abs(m - 5088) < 40:   # fin solid volume (mm^3)
        com = gmsh.model.occ.getCenterOfMass(d, t)
        ang = math.degrees(math.atan2(com[1] - AY, com[0] - AX))
        # nearest of 0, 90, 180, -90
        key = min(HINGE.keys(), key=lambda k: abs(((ang - k + 180) % 360) - 180))
        fins[key] = t
print('fin volumes by sector:', fins)
assert len(fins) == 4, fins

for k, t in fins.items():
    pt, axis, deg = HINGE[k]
    gmsh.model.occ.rotate([(3, t)], pt[0], pt[1], pt[2], axis[0], axis[1], axis[2], math.radians(deg))
    gmsh.model.occ.synchronize()
    com = gmsh.model.occ.getCenterOfMass(3, t)
    r = math.hypot(com[0] - AX, com[1] - AY)
    print(f'rotated fin sector {k}: new COM=({com[0]:.1f},{com[1]:.1f},{com[2]:.1f}) r={r:.1f}')

gmsh.write(OUT_STEP)
print('wrote', OUT_STEP)
gmsh.finalize()
