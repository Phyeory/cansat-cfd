# Writes cases/CONFIG/system/changePatchDict so gmshToFoam's default patch gets a usable type.
import sys, os
C = sys.argv[1]
d = os.path.join('cases', C, 'system')
os.makedirs(d, exist_ok=True)
open(os.path.join(d, 'changePatchDict'), 'w').write('''FoamFile { version 2.0; format ascii; class dictionary; object changePatchDict; }
tolerance 1e-6;
patchWriters
{
    sides { type slip; }
}
''')
print('changePatchDict written for', C)
