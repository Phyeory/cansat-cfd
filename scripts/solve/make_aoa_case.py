"""Create an angle-of-attack variant of a case: cases/<cfg>_aoa8 (inlet deflected
toward +x by AOA degrees, side boundaries inletOutlet so lateral flow can leave).
usage: python3 make_aoa_case.py cfg AOA_deg"""
import sys, os, re, math, shutil
cfg, aoa = sys.argv[1], float(sys.argv[2])
src = f'cases/{cfg}'; dst = f'cases/{cfg}_aoa{int(aoa)}'
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns('[1-9]*', 'postProcessing', 'log.*', '*.foam'))
a = math.radians(aoa); U = 20.0
u = f'({U*math.sin(a):.5f} 0 {U*math.cos(a):.5f})'
for f in ('U', 'p', 'k', 'omega', 'nut'):
    p = os.path.join(dst, '0', f); t = open(p).read()
    t = t.replace('uniform (0 0 20)', f'uniform {u}')
    # sides -> inletOutlet (freestream if inflow, extrapolated if outflow)
    t = re.sub(r'(    sides\s*\n    \{\s*\n        type\s+)slip;', r'\1inletOutlet;\n        inletValue      uniform ' + u + ';\n        value           uniform ' + u + ';', t)
    t = re.sub(r'(    sides\s*\n    \{\s*\n        type\s+)zeroGradient;\n        value\s+uniform 0;', r'\1inletOutlet;\n        inletValue      uniform 0;\n        value           uniform 0;', t)
    t = re.sub(r'(    sides\s*\n    \{\s*\n        type\s+)zeroGradient;', r'\1inletOutlet;\n        inletValue      uniform ' + ('0' if f == 'p' else re.search(r'uniform (\S+);', t.split('inlet')[1]).group(1)) + ';\n        value           uniform ' + ('0' if f == 'p' else re.search(r'uniform (\S+);', t.split('inlet')[1]).group(1)) + ';', t)
    open(p, 'w').write(t)
# forces at the geometric centre (reference for the pitching moment)
cd = os.path.join(dst, 'system', 'controlDict'); t = open(cd).read()
open(cd, 'w').write(t)
print('wrote', dst, 'inlet', u)
