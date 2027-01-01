"""Patch make_case.py from k-omega SST to Spalart-Allmaras turbulence."""
import pathlib, re

p = pathlib.Path('make_case.py')
s = p.read_text()

# 1. turbulence model
s = s.replace("    model         kOmegaSST;", "    model         SpalartAllmaras;")

# 2. fvSchemes: div(phi,k)/(phi,omega) -> div(phi,nuTilda)
s = s.replace("    div(phi,k)      bounded Gauss upwind;   // 1st order: SST cross-diffusion (1/omega) explodes on thin cells with linearUpwind\n    div(phi,omega)  bounded Gauss upwind;",
              "    div(phi,nuTilda) bounded Gauss upwind;  // SA: 1st order, robust on coarse wall cells")

# 3. fvSolution: residual control + relaxation for nuTilda
s = s.replace('        "(k|omega)"     1e-4;', '        "(k|omega|nuTilda)"  1e-4;')
s = s.replace('        "(k|omega)"     0.3;', '        "(k|omega|nuTilda)"  0.3;')

# 4. replace the 0/k + 0/omega block with a 0/nuTilda block
start = s.index("# ---- 0/k, 0/omega (only if turbulent; kept for SST switch) ----")
end = s.index("w(os.path.join(CASE, '0/nut')")
nutilda = '''# ---- 0/nuTilda (Spalart-Allmaras working variable; ~3*nu in the freestream) ----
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

'''
s = s[:start] + nutilda + s[end:]

# 5. nut boundary conditions for SA
s = s.replace('''    inlet
    {
        type            calculated;
        value           uniform 0;
    }
    outlet
    {
        type            calculated;
        value           uniform 0;
    }
    sides
    {
        type            calculated;
        value           uniform 0;
    }
    vessel
    {
        type            nutkWallFunction;
        value           uniform 0;
    }
    fin
    {
        type            nutkWallFunction;
        value           uniform 0;
    }
    servo
    {
        type            nutkWallFunction;
        value           uniform 0;
    }''', '''    inlet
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
    }''')

p.write_text(s)
print('make_case.py patched to Spalart-Allmaras')
print('nuTilda written:', '0/nuTilda' in s, '| k blocks left:', s.count("'0/k'"), "| omega blocks left:", s.count("'0/omega'"))