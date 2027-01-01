"""Generate the two quantitative figures used in report.tex.

Reads the OpenFOAM force/moment histories in cases/{deployed,stowed}/postProcessing
and writes report_figs/convergence.pdf and report_figs/coefficients.pdf (plus PNG
copies). Only the two can configurations (fins deployed and fins stowed) are used.
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RHO = 1.225
U = 20.0
AREF = 3.421e-3          # m^2, bare-can frontal disc (OpenFOAM Aref)
LREF = 0.1032            # m
Q = 0.5 * RHO * U * U
QA = Q * AREF
QAL = QA * LREF

COL = {'deployed': '#b03a2e', 'stowed': '#2c3e50'}
LAB = {'deployed': 'Fins deployed (4 × 90°)', 'stowed': 'Fins stowed'}

def read_dat(path):
    rows = []
    for line in open(path):
        if line.lstrip().startswith('#') or not line.strip():
            continue
        rows.append([float(x) for x in line.split()])
    return np.array(rows)

def history(cfg):
    F = read_dat(f'cases/{cfg}/postProcessing/forces/0/force.dat')
    M = read_dat(f'cases/{cfg}/postProcessing/forces/0/moment.dat')
    t = F[:, 0]
    Cd = F[:, 3] / QA
    Cm = -M[:, 2] / QAL       # OpenFOAM pitch axis is (0, -1, 0)
    return t, Cd, Cm

def mean_std(a):
    return a.mean(), a.std()  # 1/N, matching results/summary.json

os.makedirs('report_figs', exist_ok=True)
plt.rcParams.update({
    'font.family': 'serif',
    'font.size': 9.5,
    'axes.labelsize': 10,
    'axes.titlesize': 10,
    'legend.fontsize': 8.5,
    'figure.dpi': 150,
})

# ---- convergence: C_D and pitching moment ----
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.05))
for cfg in ('deployed', 'stowed'):
    t, Cd, Cm = history(cfg)
    m = t >= 40
    ax[0].plot(t[m], Cd[m], color=COL[cfg], lw=1.2, label=LAB[cfg])
    ax[1].plot(t[m], Cm[m], color=COL[cfg], lw=1.2, label=LAB[cfg])
    mu, _ = mean_std(Cm[t >= 250])
    ax[1].axhline(mu, color=COL[cfg], ls='--', lw=0.8, alpha=0.8)

for a in ax:
    a.axvspan(250, 300, color='0.88', zorder=0)
    a.set_xlim(40, 305)
    a.grid(alpha=0.25)
    a.set_xlabel('SIMPLE iteration')
ax[0].set_ylabel(r'$C_D = F_z/(q_\infty A_{\mathrm{ref}})$')
ax[0].set_title(r'Drag coefficient')
ax[0].set_ylim(0, 7.5)
ax[0].legend(loc='upper right', frameon=False)
ax[1].set_ylabel(r'$C_m = -M_y/(q_\infty A_{\mathrm{ref}} l_{\mathrm{ref}})$')
ax[1].set_title(r'Pitching-moment coefficient')
fig.tight_layout()
fig.savefig('report_figs/convergence.pdf')
fig.savefig('report_figs/convergence.png')
plt.close(fig)

# ---- final drag breakdown and C_D ----
data = {}
for cfg in ('deployed', 'stowed'):
    F = read_dat(f'cases/{cfg}/postProcessing/forces/0/force.dat')
    s = F[:, 0] >= 250
    Fp = F[s, 6].mean()   # pressure z
    Fv = F[s, 9].mean()   # viscous z
    Fz = F[s, 3].mean()
    Fzs = F[s, 3].std()
    data[cfg] = dict(Fp=Fp, Fv=Fv, Fz=Fz, Fzs=Fzs, Cd=Fz / QA,
                     Cds=Fzs / QA)

fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.95))
order = ['deployed', 'stowed']
for i, cfg in enumerate(order):
    d = data[cfg]
    ax[0].barh(i, d['Fp'], color=COL[cfg], height=0.5)
    ax[0].barh(i, d['Fv'], left=d['Fp'], color='0.72', height=0.5)
    ax[0].text(d['Fp'] + d['Fv'] + 0.05, i, f"{d['Fz']:.3f} N", va='center', fontsize=8.5)
ax[0].set_yticks(range(len(order)))
ax[0].set_yticklabels(['Deployed', 'Stowed'])
ax[0].invert_yaxis()
ax[0].set_xlabel('Drag force in +z [N]')
ax[0].set_xlim(0, 5.1)
ax[0].set_title('Drag split (pressure / viscous)')
ax[0].grid(axis='x', alpha=0.25)
ax[0].bar(0, 0, color=COL['deployed'], label='pressure')
ax[0].bar(0, 0, color='0.72', label='viscous')
ax[0].legend(frameon=False, loc='lower right')

for i, cfg in enumerate(order):
    d = data[cfg]
    ax[1].bar(i, d['Cd'], yerr=d['Cds'], color=COL[cfg], capsize=3, width=0.45)
    ax[1].text(i, d['Cd'] + d['Cds'] + 0.12, f"{d['Cd']:.3f}", ha='center', fontsize=8.5)
ax[1].set_xticks(range(len(order)))
ax[1].set_xticklabels(['Deployed', 'Stowed'])
ax[1].set_xlim(-0.6, 1.6)
ax[1].set_ylabel(r'$C_D$')
ax[1].set_ylim(0, 6.0)
ax[1].set_title('Drag coefficient (bare-can $A_{\\mathrm{ref}}$)')
ax[1].grid(axis='y', alpha=0.25)
fig.tight_layout()
fig.savefig('report_figs/coefficients.pdf')
fig.savefig('report_figs/coefficients.png')
plt.close(fig)

print('wrote report_figs/convergence.{pdf,png}, report_figs/coefficients.{pdf,png}')
