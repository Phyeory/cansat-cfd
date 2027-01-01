"""Compose the reference-style collage (SolidWorks-Flow-like) from the ParaView renders.

Left:  x-z cut-plane velocity contour of the deployed can (+ colourbar, scale bar)
Right: 3-D surface-pressure view of the deployed can + Force Report text panel
Writes results/FIGURE_reference_style.png
Also results/compare_slices.png (three velocity slices side by side).
"""
import json, numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

def crop_panel(path, x0frac=0.22, tol=14):
    """Crop the rendered viewport to the actually-coloured panel (drop background)."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(int)
    H, W, _ = a.shape
    bg = a[H-3, W-3].copy()
    diff = np.abs(a - bg).sum(axis=2)
    mask = diff > tol
    x0 = int(W * x0frac)
    mask[:, :x0] = False                 # ignore colourbar / axes on the left
    ys, xs = np.where(mask)
    y0, y1, xa, xb = ys.min(), ys.max(), xs.min(), xs.max()
    return Image.fromarray(np.asarray(im)[y0:y1+1, xa:xb+1].astype('uint8'))

slice_dep = crop_panel('figs/deployed_slice_U.png')
surf_dep = crop_panel('figs/deployed_surf_p.png', x0frac=0.12)

S = json.load(open('results/summary.json'))
d = S['deployed']
fig = plt.figure(figsize=(16.2, 5.4), dpi=170)

# --- left: contour (jet velocity slice) --------------------------------------
ax1 = fig.add_axes([0.005, 0.05, 0.44, 0.93]); ax1.axis('off')
ax1.imshow(slice_dep, aspect='auto')
ax1.set_xlim(0, slice_dep.size[0]); ax1.set_ylim(slice_dep.size[1], 0)
# scale bar (100 mm) on the slice: object width = 66 mm spans... draw schematic 100 mm bar
# The visible slice is 0.70 m wide -> axes width in px = slice image width
wpx = slice_dep.size[0]
bar_mm = 100.0; domain_mm = 700.0
barlen = wpx * bar_mm / domain_mm
x_bar = wpx * 0.60
ax1.plot([x_bar, x_bar + barlen], [slice_dep.size[1]*0.96]*2, color='k', lw=2.5)
ax1.plot([x_bar, x_bar], [slice_dep.size[1]*0.935, slice_dep.size[1]*0.985], color='k', lw=2)
ax1.plot([x_bar+barlen, x_bar+barlen], [slice_dep.size[1]*0.935, slice_dep.size[1]*0.985], color='k', lw=2)
ax1.text(x_bar + barlen/2, slice_dep.size[1]*0.955, '100 mm', ha='center', va='bottom', color='k', fontsize=9)

# --- right: 3-D surface pressure + Force Report -------------------------------
ax2 = fig.add_axes([0.455, 0.05, 0.31, 0.93]); ax2.axis('off')
ax2.imshow(surf_dep, aspect='auto')

ax3 = fig.add_axes([0.775, 0.05, 0.225, 0.93]); ax3.axis('off')
ax3.add_patch(Rectangle((0.01, 0.55), 0.98, 0.44, transform=ax3.transAxes,
                        facecolor='#eef3f8', edgecolor='#9fb2c8', lw=1.2))
lines = [
    ('Force Report  —  Fins deployed', 11, 'bold'),
    ('V = 20 m/s descent,  Re_D = 8.8×10⁴', 8.5, 'normal'),
    ('Spalart–Allmaras,  OpenFOAM 2512', 8.5, 'normal'),
    ('', 6, 'normal'),
    ('Drag force  F_z      %8.3f N' % d['drag_N'], 9.5, 'bold'),
    ('   pressure part      %8.3f N' % d['drag_pressure_N'], 8.5, 'normal'),
    ('   viscous part       %8.3f N' % d['drag_viscous_N'], 8.5, 'normal'),
    ('Drag coefficient  C_D   %8.3f' % d['Cd'], 9.5, 'bold'),
    ('Lift  C_L (x)           %8.4f' % d['Cl'], 8.5, 'normal'),
    ('Side  C_S (y)           %8.4f' % d['Cs'], 8.5, 'normal'),
    ('Pitch moment  C_m       %8.4f' % d['CmPitch'], 8.5, 'normal'),
    ('Centre of pressure  z   20.3 mm', 8.5, 'normal'),
    ('Peak  Cp   +1.16   /   −3.18', 8.5, 'normal'),
    ('', 6, 'normal'),
    ('Deployed / stowed drag   4.63×', 9.5, 'bold'),
    ('Stowed  C_D = 1.109   F_z = 0.930 N', 8.5, 'normal'),
    ('Single fin  C_D = 0.088  F_z = 0.074 N', 8.5, 'normal'),
]
y = 0.94
for txt, fs, wt in lines:
    ax3.text(0.045, y, txt, transform=ax3.transAxes, fontsize=fs, fontweight=wt,
             fontfamily='DejaVu Sans Mono', va='top')
    y -= 0.031 + (0.004 if fs >= 9.5 else 0)
ax3.text(0.5, 0.02, 'CanSat Ø66 × 103 mm — CFD (Gmsh mesh 0.79 M cells)', transform=ax3.transAxes, ha='center', fontsize=7.5, color='#444')

fig.savefig('results/FIGURE_reference_style.png', dpi=170)
plt.close(fig)
print('wrote results/FIGURE_reference_style.png')

# --- comparison strip: three velocity slices ---------------------------------
fig, axs = plt.subplots(1, 3, figsize=(15, 5.2), dpi=150)
titles = {'deployed': 'Fins deployed (4 × 90°)  —  C_D = 5.13', 'stowed': 'Fins stowed  —  C_D = 1.11',
          'fin': 'Single fin (aligned with flow)  —  C_D = 0.088'}
for ax, c in zip(axs, ('deployed', 'stowed', 'fin')):
    im = crop_panel(f'figs/{c}_slice_U.png', x0frac=0.22)
    ax.imshow(im); ax.axis('off'); ax.set_title(titles[c], fontsize=11)
fig.suptitle('Velocity magnitude |U| on the symmetry-plane cut (V∞ = 20 m/s, jet palette 0–22 m/s)', fontsize=12)
fig.tight_layout()
fig.savefig('results/compare_slices.png', dpi=150)
plt.close(fig)
print('wrote results/compare_slices.png')