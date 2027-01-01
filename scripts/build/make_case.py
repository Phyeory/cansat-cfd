"""Generate an OpenFOAM case directory (simpleFoam, k-omega SST) for a gmsh mesh.

Flow setup (defaults, matching a recovery-descent CanSat):
  V = 20 m/s downward descent: can falls bottom-first; air approaches from
  below: inflow base plane z=-0.685 blowing +Z at 20 m/s, can axis vertical.
  Air at ~sea level: nu = 1.5e-5, rho = 1.225 (constant-property incompressible).
  Re_D = V*D/nu = 20*0.066/1.5e-5 = 88,000 (turbulent regime at 20 m/s).

Mesh coordinates: Gmsh meshes are in mm with can axis on +Z, can bottom z=0,
top z=103.2. The case is scaled by gmshToFoam -scale 0.001 -> metres
(can: 0.066 dia x 0.1032 tall, domain [-0.35,0.35]x[-0.35,0.35]x[-0.685,0.415]).

Patches from gmsh: 'frontBackAndSides' -> slip? No: assign per-name:
  inlet  (z=-0.685): fixedValue U=(0 0 20), turbulenceIntensity inlets for k/omega
  outlet (z= 0.415): fixedValue p=0
  walls  (x/y faces): slip (far-field sides)  -- via empty? use slip type
  vessel / fin / servo: noSlip walls, nutkWallFunction, kqRWallFunction,
  omegaWallFunction
Force/moment functionObject 'forceCoeffs' on all wall patches, CoM at
(0, 0, 0.0516) (can mid-height, mm z=51.6 -> m). Also a 'forces' object.

usage: ./scripts/gpy scripts/build/make_case.py CONFIG  (CONFIG = deployed|stowed|fin)  -> cases/CONFIG/
Requires cases/CONFIG/constant/polyMesh to already exist (from gmshToFoam).
"""
import os, sys, shutil

CFG = sys.argv[1]
CASE = os.path.join('cases', CFG)
os.makedirs(os.path.join(CASE, 'system'), exist_ok=True)
os.makedirs(os.path.join(CASE, 'constant'), exist_ok=True)
os.makedirs(os.path.join(CASE, '0'), exist_ok=True)

U_IN = 20.0
NU = 1.5e-5
RHO = 1.225
I_TURB = 0.01
K_IN = 1.5 * (U_IN * I_TURB) ** 2
OMEGA_IN = K_IN ** 0.5 / (0.09 ** 0.25 * 0.01)  # w = sqrt(k)/(Cmu^1/4 * l), l=1cm

WALLS = '(fin)' if CFG == 'fin' else '(vessel fin)'

HDR = """/*--------------------------------*- C++ -*----------------------------------\\
| =========                 |                                                 |
| \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |
|  \\\\    /   O peration     | Version:  2512                                  |
|   \\\\  /    A nd           | Website:  www.openfoam.com                      |
|    \\\\/     M anipulation  |                                                 |
\\*---------------------------------------------------------------------------*/
FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    location    "{loc}";
    object      {obj};
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
"""

def w(path, txt):
    with open(path, 'w') as f: f.write(txt)

# ---- transportProperties ----
w(os.path.join(CASE, 'constant/transportProperties'), HDR.format(cls='dictionary', loc='"constant"', obj='transportProperties') + """
transportModel  Newtonian;

nu              1.5e-05;
""")

# ---- turbulenceProperties ----
w(os.path.join(CASE, 'constant/turbulenceProperties'), HDR.format(cls='dictionary', loc='"constant"', obj='turbulenceProperties') + """
simulationType  RAS;

RAS
{
    model         SpalartAllmaras;
    turbulence    on;
    printCoeffs    on;
}
""")

# ---- fvSchemes ----
w(os.path.join(CASE, 'system/fvSchemes'), HDR.format(cls='dictionary', loc='"system"', obj='fvSchemes') + """
ddtSchemes
{
    default         steadyState;
}

gradSchemes
{
    default         Gauss linear;
}

divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss upwind;
    div(phi,nuTilda) bounded Gauss upwind;  // SA: 1st order, robust on coarse wall cells
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
    div((nuEff*dev(T(grad(U))))) Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear corrected;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         corrected;
}

wallDist
{
    method meshWave;
}
""")

# ---- fvSolution ----
w(os.path.join(CASE, 'system/fvSolution'), HDR.format(cls='dictionary', loc='"system"', obj='fvSolution') + """
solvers
{
    p
    {
        // PCG + diagonal (Jacobi): this mesh spans face areas 1e-11..2e-4 m^2 (0.35 mm
        // cells at the hinge bores up to 12 mm far-field). GAMG's faceAreaPair
        // agglomeration produces a singular coarse level on that range (verified:
        // "Singular matrix" with a direct coarsest solve), and DIC's incomplete-
        // Cholesky cancels to zero on the thin cusp-cell chains (sigFpe).
        solver           PCG;
        preconditioner   diagonal;
        tolerance        1e-06;
        relTol           0.05;
        maxIter          400;
    }

    "(U|k|omega|nuTilda)"
    {
        solver           smoothSolver;
        smoother         symGaussSeidel;
        tolerance        1e-07;
        relTol           0.1;
        maxIter          20;
    }
}

SIMPLE
{
    nNonOrthogonalCorrectors 2;
    consistent      no;     // plain SIMPLE: SIMPLEC's rAtU can cancel to zero on tiny cells

    residualControl
    {
        U               1e-4;
        p               1e-4;
        "(k|omega|nuTilda)"  1e-4;
    }
}

relaxationFactors
{
    fields
    {
        p               0.2;
    }
    equations
    {
        U               0.3;
        "(k|omega|nuTilda)"  0.2;
    }
}
""")

# ---- controlDict ----
w(os.path.join(CASE, 'system/controlDict'), HDR.format(cls='dictionary', loc='"system"', obj='controlDict', walls=WALLS) + f"""
application     simpleFoam;

startFrom       startTime;
startTime       0;
endTime         800;
deltaT          1;
writeControl    timeStep;
writeInterval   25;
purgeWrite      4;

functions
{{
    forceCoeffs
    {{
        type            forceCoeffs;
        libs            (forces);
        writeControl    timeStep;
        writeInterval   10;
        patches         {WALLS};
        rho             rhoInf;
        rhoInf          1.225;
        liftDir         (1 0 0);
        dragDir         (0 0 1);
        CofR            (0 0 0.0516);
        pitchAxis       (0 1 0);
        magUInf         20;
        lRef            0.1032;
        Aref            0.003421;
    }}

    forces
    {{
        type            forces;
        libs            (forces);
        writeControl    timeStep;
        writeInterval   10;
        patches         {WALLS};
        rho             rhoInf;
        rhoInf          1.225;
        CofR            (0 0 0.0516);
    }}
}}
""")

# ---- 0/U ----
w(os.path.join(CASE, '0/U'), HDR.format(cls='volVectorField', loc='"0"', obj='U') + """
dimensions      [0 1 -1 0 0 0 0];

internalField   uniform (0 0 20);

boundaryField
{
    inlet
    {
        type            fixedValue;
        value           uniform (0 0 20);
    }
    outlet
    {
        type            fixedValue;
        value           uniform (0 0 20);
    }
    sides
    {
        type            slip;
    }
    vessel
    {
        type            noSlip;
    }
    fin
    {
        type            noSlip;
    }
    servo
    {
        type            noSlip;
    }
}
""")

# ---- 0/p ----
w(os.path.join(CASE, '0/p'), HDR.format(cls='volScalarField', loc='"0"', obj='p') + """
dimensions      [0 2 -2 0 0 0 0];

internalField   uniform 0;

boundaryField
{
    inlet
    {
        type            zeroGradient;
    }
    outlet
    {
        type            fixedValue;
        value           uniform 0;
    }
    sides
    {
        type            zeroGradient;
    }
    vessel
    {
        type            zeroGradient;
    }
    fin
    {
        type            zeroGradient;
    }
    servo
    {
        type            zeroGradient;
    }
}
""")

# ---- 0/nuTilda (Spalart-Allmaras working variable; ~3*nu in the freestream) ----
NU_TILDA_IN = 3.0 * NU
w(os.path.join(CASE, '0/nuTilda'), HDR.format(cls='volScalarField', loc='"0"', obj='nuTilda') + f"""
dimensions      [0 2 -1 0 0 0 0];

internalField   uniform {NU_TILDA_IN:.6g};

boundaryField
{{
    inlet
    {{
        type            fixedValue;
        value           uniform {NU_TILDA_IN:.6g};
    }}
    outlet
    {{
        type            inletOutlet;
        inletValue      uniform {NU_TILDA_IN:.6g};
        value           uniform {NU_TILDA_IN:.6g};
    }}
    sides
    {{
        type            zeroGradient;
    }}
    vessel
    {{
        type            fixedValue;
        value           uniform 0;
    }}
    fin
    {{
        type            fixedValue;
        value           uniform 0;
    }}
    servo
    {{
        type            fixedValue;
        value           uniform 0;
    }}
}}
""")

w(os.path.join(CASE, '0/nut'), HDR.format(cls='volScalarField', loc='"0"', obj='nut') + """
dimensions      [0 2 -1 0 0 0 0];

internalField   uniform 0;

boundaryField
{
    inlet
    {
        type            fixedValue;
        value           uniform 0;
    }
    outlet
    {
        type            zeroGradient;
    }
    sides
    {
        type            zeroGradient;
    }
    vessel
    {
        type            nutUSpaldingWallFunction;
        value           uniform 0;
    }
    fin
    {
        type            nutUSpaldingWallFunction;
        value           uniform 0;
    }
    servo
    {
        type            nutUSpaldingWallFunction;
        value           uniform 0;
    }
}
""")


# ---- drop boundaryField entries for patches absent from the mesh ----
import re as _re
bnd = os.path.join(CASE, 'constant', 'polyMesh', 'boundary')
if os.path.exists(bnd):
    txt = open(bnd).read()
    present = set(_re.findall(r'^\s{4}([A-Za-z_][\w]*)\s*\n\s*\{', txt, _re.M))
    present.discard('patchBounds')
    # keep only names with nFaces > 0
    zero = set()
    for m in _re.finditer(r'^\s{4}([A-Za-z_]\w*)\s*\n\s*\{[^}]*?nFaces\s+(\d+)\s*;', txt, _re.M | _re.S):
        if int(m.group(2)) == 0: zero.add(m.group(1))
    keep = present  # zero-face patches still need field entries
    # gmshToFoam writes every patch as 'patch'; wall functions need 'wall'
    t = open(bnd).read()
    for name in ('vessel', 'fin', 'servo'):
        if name in present:
            t = _re.sub(r'(\n    ' + name + r'\s*\n    \{\s*\n\s*type\s+)patch;', r'\1wall;', t)
    open(bnd, 'w').write(t)
    zero = set()
    for f in ('U', 'p', 'k', 'omega', 'nut'):
        fp = os.path.join(CASE, '0', f)
        if not os.path.exists(fp): continue
        t = open(fp).read()
        for name in ('vessel', 'fin', 'servo'):
            if name not in keep:
                t = _re.sub(r'\n    ' + name + r'\s*\n    \{[^}]*\}\n', '\n', t)
        open(fp, 'w').write(t)
    print('patches kept in fields:', sorted(keep))

print('case written:', CASE)
