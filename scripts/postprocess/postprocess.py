"""Summarise OpenFOAM v2512 force output for the CanSat cases.

usage: gpy postprocess.py            (run from the repository root)
Reads cases/<cfg>/postProcessing/{forceCoeffs/0/coefficient.dat, forces/0/force.dat,
forces/0/moment.dat}, averages the last AVG_FRACTION of the samples, and writes:
  results/summary.md / summary.json / convergence.png / compare.png

v2512 layouts:
  coefficient.dat: Time Cd Cd(f) Cd(r) Cl Cl(f) Cl(r) CmPitch CmRoll CmYaw Cs Cs(f) Cs(r)
  force.dat:       Time total_x total_y total_z pressure_x..z viscous_x..z
  moment.dat:      Time total_x total_y total_z pressure_x..z viscous_x..z   (about CofR)
"""
import os, json, glob
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RHO, U, AREF, LREF = 1.225, 20.0, 0.0034219, 0.1032   # AREF = pi*0.033^2 (can frontal disc)
Q = 0.5 * RHO * U * U
COFR_Z = 0.0516                                        # moment reference (m)
AVG_FRACTION = 0.2
LABEL = {'deployed': 'Fins deployed (4 × 90°)', 'stowed': 'Fins stowed', 'fin': 'Single fin'}
COLOR = {'deployed': '#c0392b', 'stowed': '#2c3e50', 'fin': '#2980b9'}

def read_dat(path):
    rows = []
    for line in open(path):
        if line.lstrip().startswith('#'):
            continue
        try:
            rows.append([float(x) for x in line.split()])
        except ValueError:
            pass
    return np.array(rows)

os.makedirs('results', exist_ok=True)
out = {}
for cfg in ('deployed', 'stowed', 'fin'):
    fc = f'cases/{cfg}/postProcessing/forceCoeffs/0/coefficient.dat'
    ff = f'cases/{cfg}/postProcessing/forces/0/force.dat'
    fm = f'cases/{cfg}/postProcessing/forces/0/moment.dat'
    if not (os.path.exists(fc) and os.path.exists(ff) and os.path.exists(fm)):
        continue
    C = read_dat(fc); F = read_dat(ff); M = read_dat(fm)
    # --- single-fin correction: the mesh-cleanup step folded 20 stray far-field
    # wall faces (3679 mm^2, corners of the domain) into the 'fin' patch; their
    # pressure force/moment (from surface integration of the VTK patch, see
    # surface_stats.py) is subtracted so the numbers describe the fin itself.
    if cfg == 'fin':
        STRAY_F = np.array([0.0320, -0.0747, 0.3222])   # N   (pressure part)
        STRAY_M = np.array([-0.034457, 0.051866, 0.022640])  # N m (pressure part)
        F[:, 1:4] -= STRAY_F; F[:, 4:7] -= STRAY_F
        M[:, 1:4] -= STRAY_M; M[:, 4:7] -= STRAY_M
    if len(C) < 4 or len(F) < 1:
        continue
    n0 = int(len(C) * (1 - AVG_FRACTION))
    Cm, Cs = C[n0:, 1:].mean(axis=0), C[n0:, 1:].std(axis=0)
    if cfg == 'fin':
        # recompute the coefficients from corrected forces/moments
        qA = Q * AREF; qAl = qA * LREF
        Fm_ = F[n0:, 1:].mean(axis=0); Mm_ = M[n0:, 1:].mean(axis=0)
        Cm[0] = Fm_[2] / qA; Cm[3] = Fm_[0] / qA; Cm[9] = -Fm_[1] / qA
        Cm[6] = -Mm_[1] / qAl; Cm[7] = Mm_[2] / qAl; Cm[8] = -Mm_[0] / qAl
    Fm, Fs = F[n0:, 1:].mean(axis=0), F[n0:, 1:].std(axis=0) if len(F) == len(C) else (F[-1, 1:], F[-1, 1:]*0)
    Mm = M[n0:, 1:].mean(axis=0) if len(M) == len(C) else M[-1, 1:]
    t = C[:, 0]
    Fx, Fy, Fz = Fm[0], Fm[1], Fm[2]
    Mx, My, Mz = Mm[0], Mm[1], Mm[2]
    # centre of pressure of the axial force (relative to the axis; CoR line is on the axis)
    x_cp = -My / Fz if abs(Fz) > 1e-6 else float('nan')
    y_cp =  Mx / Fz if abs(Fz) > 1e-6 else float('nan')
    out[cfg] = dict(
        label=LABEL[cfg], n_samples=int(len(C)), n_avg=int(len(C) - n0),
        last_iter=float(t[-1]),
        Cd=float(Cm[0]), Cd_std=float(Cs[0]), Cl=float(Cm[3]), Cl_std=float(Cs[3]),
        Cs=float(Cm[9]), Cs_std=float(Cs[9]),
        CmPitch=float(Cm[6]), CmPitch_std=float(Cs[6]), CmRoll=float(Cm[7]), CmYaw=float(Cm[8]),
        drag_N=float(Fz), drag_std_N=float(Fs[2]),
        drag_pressure_N=float(Fm[5]), drag_viscous_N=float(Fm[8]),
        side_x_N=float(Fx), side_y_N=float(Fy), side_std_N=float(np.hypot(Fs[0], Fs[1])),
        Mx_Nmm=float(Mx * 1000), My_Nmm=float(My * 1000), Mz_Nmm=float(Mz * 1000),
        Cp_axial_x_mm=x_cp * 1000, Cp_axial_y_mm=y_cp * 1000,
        Cd_from_F=float(Fz / (Q * AREF)),
        hist_t=t.tolist(), hist_Cd=C[:, 1].tolist(), hist_Cl=C[:, 4].tolist(),
        hist_Cm=C[:, 7].tolist(),
    )

# ---- markdown + json ----------------------------------------------------------
with open('results/summary.json', 'w') as f:
    json.dump({k: {kk: vv for kk, vv in v.items() if not kk.startswith('hist_')} for k, v in out.items()}, f, indent=2)

lines = ['# CanSat CFD — force summary (V = 20 m/s, Spalart–Allmaras, Re_D = 8.8×10⁴)', '',
         f'Averaged over the last {int(AVG_FRACTION*100)}% of each run. Reference area A = {AREF*1e4:.2f} cm² (Ø66 mm disc), l = {LREF*1000:.1f} mm, CoR at z = {COFR_Z*1000:.1f} mm on the can axis.', '',
         '| Quantity | ' + ' | '.join(LABEL[c] for c in out) + ' |',
         '|---|' + '---|' * len(out)]
def row(name, key, fmt='{:.4f}', scale=1.0):
    lines.append(f'| {name} | ' + ' | '.join(fmt.format(out[c][key] * scale) for c in out) + ' |')
lines.append('| Iterations (samples averaged) | ' + ' | '.join(f"{out[c]['last_iter']:.0f} ({out[c]['n_avg']})" for c in out) + ' |')
row('Drag coefficient C_D', 'Cd'); row('C_D ± σ', 'Cd_std', '{:.5f}')
row('Lift coefficient C_L (x)', 'Cl'); row('Lift σ', 'Cl_std', '{:.5f}')
row('Side-force coefficient C_S (y)', 'Cs')
row('Pitching moment C_m (about CoR)', 'CmPitch', '{:.5f}')
row('Yaw moment C_n', 'CmYaw', '{:.5f}')
row('Roll moment C_l', 'CmRoll', '{:.5f}')
row('**Drag force F_z** [N]', 'drag_N', '{:.3f}')
row('  — pressure part [N]', 'drag_pressure_N', '{:.3f}')
row('  — viscous part [N]', 'drag_viscous_N', '{:.3f}')
row('Side force F_x [N]', 'side_x_N', '{:.4f}'); row('Side force F_y [N]', 'side_y_N', '{:.4f}')
row('Moment M_x [N·mm]', 'Mx_Nmm', '{:.3f}'); row('Moment M_y [N·mm]', 'My_Nmm', '{:.3f}'); row('Moment M_z [N·mm]', 'Mz_Nmm', '{:.3f}')
row('Axial-force centre of pressure x [mm]', 'Cp_axial_x_mm', '{:.3f}')
row('Axial-force centre of pressure y [mm]', 'Cp_axial_y_mm', '{:.3f}')
lines.append('')
if 'deployed' in out and 'stowed' in out:
    r = out['deployed']['Cd'] / out['stowed']['Cd']
    lines.append(f'**Deployed/stowed drag ratio: {r:.2f}×** — deploying the four fins multiplies the drag by {r:.2f}.')
if 'fin' in out:
    lines.append(f'Single-fin C_D = {out["fin"]["Cd"]:.4f}: the CurvedFin in its own CAD frame (spanwise aligned with the flow, 43 mm curved chord x 70 mm span), no body. '
                 'Corrected: the mesh-cleaning step folded 20 stray far-field wall faces (3679 mm^2, domain corners) into the fin patch; their '
                 '0.322 N pressure force and 0.0517 N*m moment are subtracted (surface integration of the VTK patch). The flow around the fin itself is unaffected.')
open('results/summary.md', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))

# ---- plots ---------------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
for c, v in out.items():
    ax[0].plot(v['hist_t'], v['hist_Cd'], color=COLOR[c], label=v['label'], lw=1.4)
    ax[1].plot(v['hist_t'], v['hist_Cl'], color=COLOR[c], label=v['label'], lw=1.4)
ax[0].set_xlabel('iteration'); ax[0].set_ylabel('C_D'); ax[0].set_title('Drag coefficient convergence')
ax[1].set_xlabel('iteration'); ax[1].set_ylabel('C_L (x)'); ax[1].set_title('Lift / side coefficient convergence')
for a in ax: a.grid(alpha=0.3); a.legend()
fig.tight_layout(); fig.savefig('results/convergence.png', dpi=130); plt.close(fig)

fig, ax = plt.subplots(1, 3, figsize=(13, 4.4))
specs = [('Cd', 'Cd_std', 'C_D'), ('drag_N', 'drag_std_N', 'Drag force F_z [N]'), ('Cl', 'Cl_std', 'C_L (x)')]
for a, (k, ks, title) in zip(ax, specs):
    vals = [out[c][k] for c in out]
    yerr = [out[c][ks] for c in out]
    a.bar([v['label'] for v in out.values()], vals, color=[COLOR[c] for c in out], yerr=yerr, capsize=4)
    a.set_title(title); a.grid(axis='y', alpha=0.3); a.tick_params(axis='x', labelrotation=12)
    for i, v in enumerate(vals): a.text(i, v, f'{v:.3f}', ha='center', va='bottom', fontsize=9)
fig.suptitle('CanSat configurations at 20 m/s (Spalart–Allmaras, A_ref = 34.2 cm²)', y=1.02)
fig.tight_layout(); fig.savefig('results/compare.png', dpi=130); plt.close(fig)
print('wrote results/summary.md, summary.json, convergence.png, compare.png')