"""Render reference-style CFD figures from foamToVTK output (ParaView pvbatch).

usage: pvbatch render_vtk.py CONFIG TIME OUT_PREFIX
  CONFIG      deployed | stowed | fin
  TIME        time directory label, e.g. 300
  OUT_PREFIX  e.g. figs/deployed

Expects cases/<cfg>/VTK/<cfg>_<TIME>/internal.vtu + boundary/*.vtp
(created by: cd cases/<cfg> && foamToVTK -time <TIME> -fields '(U p)' -ascii -overwrite)

Figures:
  <prefix>_slice_U.png   x-z slice of |U| (jet palette) + body silhouette
  <prefix>_slice_p.png   x-z slice of kinematic pressure p
  <prefix>_surf_p.png    wall surface pressure (3D)
  <prefix>_mesh.png      mesh slice with cell edges
  <prefix>_stream.png    streamlines coloured by |U|
"""
import os, sys
from paraview.simple import *

cfg, tlab, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
base = f'cases/{cfg}/VTK/{cfg}_{tlab}'
vtu = f'{base}/internal.vtu'
bdir = f'{base}/boundary_clean'
if not os.path.isdir(bdir):          # fall back to the raw patches
    bdir = f'{base}/boundary'
walls = ['fin'] if cfg == 'fin' else ['vessel', 'fin', 'servo']
SLICE_ORIGIN = [0.0, 0.06, 0.05] if cfg == 'fin' else [0.0, 0.0, 0.05]
os.makedirs(os.path.dirname(prefix) or '.', exist_ok=True)

# ---------------- helpers ----------------
def jet_lut():
    """Classic CFD jet: blue -> cyan -> green -> yellow -> red."""
    lut = GetColorTransferFunction('jet')
    lut.RGBPoints = [0.00, 0.0, 0.0, 0.5,
                     0.25, 0.0, 0.6, 1.0,
                     0.50, 0.0, 1.0, 0.0,
                     0.75, 1.0, 1.0, 0.0,
                     1.00, 1.0, 0.0, 0.0]
    lut.ColorSpace = 'RGB'
    lut.NanColor = [0.5, 0.5, 0.5]
    return lut

def make_view():
    v = CreateView('RenderView')
    v.ViewSize = [1400, 1000]
    v.Background = [0.94, 0.95, 0.97]
    v.OrientationAxesVisibility = 1
    return v

def add_scalar_bar(v, lut, title):
    sb = GetScalarBar(lut, v)
    sb.Title = title
    sb.Orientation = 'Vertical'
    sb.TitleColor = [0.05, 0.05, 0.05]
    sb.LabelColor = [0.05, 0.05, 0.05]
    sb.ScalarBarLength = 0.55
    sb.WindowLocation = 'Lower Left Corner'
    return sb

def read_internal():
    r = XMLUnstructuredGridReader(FileName=[vtu])
    r.UpdatePipeline()
    return r

def read_patches():
    out = []
    for name in walls:
        f = os.path.join(bdir, name + '.vtp')
        if os.path.exists(f) and os.path.getsize(f) > 500:
            pr = XMLPolyDataReader(FileName=[f])
            pr.UpdatePipeline()
            out.append((name, pr))
    return out

def show_body(v, patches, color=(0.06, 0.1, 0.65), edges=False):
    for name, p in patches:
        d = Show(p, v)
        d.Representation = 'Surface With Edges' if edges else 'Surface'
        d.ColorArrayName = [None, '']
        d.DiffuseColor = color
        d.AmbientColor = color
        d.SpecularColor = [0.25, 0.25, 0.25]
        d.EdgeColor = [0.03, 0.03, 0.25]
        d.LineWidth = 0.7

def side_camera(v, zoom=1.0):
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 0.05)
    cam.SetPosition(0.0, -1.2, 0.05)
    cam.SetViewUp(0, 0, 1)
    v.ResetCamera()
    cam.Zoom(zoom)

def iso_camera(v, zoom=1.0):
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 0.05)
    cam.SetPosition(0.30, -0.42, 0.30)
    cam.SetViewUp(0, 0, 1)
    v.ResetCamera()
    cam.Zoom(zoom)

# ---------------- 1. slice of |U| ----------------
def slice_fig(comp, title, rng, fname, zoom):
    r = read_internal()
    sl = Slice(Input=r)
    sl.SliceType = 'Plane'
    sl.SliceType.Origin = SLICE_ORIGIN
    sl.SliceType.Normal = [0.0, 1.0, 0.0]
    sl.UpdatePipeline()
    v = make_view()
    d = Show(sl, v)
    d.Representation = 'Surface'
    if comp == 'U':
        ColorBy(d, ('CELLS', 'U', 'Magnitude'))
    else:
        ColorBy(d, ('CELLS', 'p'))
    lut = jet_lut()
    lut.RescaleTransferFunction(rng[0], rng[1])
    d.LookupTable = lut
    add_scalar_bar(v, lut, title)
    patches = read_patches()
    show_body(v, patches)
    side_camera(v, zoom)
    SaveScreenshot(fname, v, ImageResolution=[1400, 1000])
    Delete(v)

# ---------------- 2. surface pressure ----------------
def surf_fig(rng, fname, zoom, view='iso'):
    patches = read_patches()
    v = make_view()
    for name, p in patches:
        d = Show(p, v)
        d.Representation = 'Surface With Edges'
        ColorBy(d, ('POINTS', 'p'))
        lut = jet_lut()
        lut.RescaleTransferFunction(rng[0], rng[1])
        d.LookupTable = lut
        d.EdgeColor = [0.15, 0.15, 0.15]
        d.LineWidth = 0.5
        add_scalar_bar(v, lut, 'p [m²/s²]')
    if view == 'iso':
        iso_camera(v, zoom)
    else:
        cam = v.GetActiveCamera()
        cam.SetFocalPoint(0, 0, 0.05); cam.SetPosition(0, 0, 0.9); cam.SetViewUp(0, 1, 0)
        v.ResetCamera(); cam.Zoom(zoom)
    SaveScreenshot(fname, v, ImageResolution=[1400, 1000])
    Delete(v)

# ---------------- 3. mesh slice ----------------
def mesh_fig(fname, zoom):
    r = read_internal()
    sl = Slice(Input=r)
    sl.SliceType = 'Plane'
    sl.SliceType.Origin = SLICE_ORIGIN
    sl.SliceType.Normal = [0.0, 1.0, 0.0]
    sl.UpdatePipeline()
    v = make_view()
    v.Background = [1.0, 1.0, 1.0]
    d = Show(sl, v)
    d.Representation = 'Surface With Edges'
    d.ColorArrayName = [None, '']
    d.DiffuseColor = [0.85, 0.9, 1.0]
    d.AmbientColor = [0.85, 0.9, 1.0]
    d.EdgeColor = [0.15, 0.25, 0.65]
    d.LineWidth = 0.5
    patches = read_patches()
    show_body(v, patches, color=(0.05, 0.08, 0.6), edges=True)
    side_camera(v, zoom)
    SaveScreenshot(fname, v, ImageResolution=[1400, 1000])
    Delete(v)

# ---------------- 4. streamlines ----------------
def stream_fig(fname, zoom):
    r = read_internal()
    tr = StreamTracer(Input=r)
    # ParaView 6: the seed source is the embedded SeedType Line object
    tr.SeedType.Point1 = [-0.09, -0.06, -0.45]
    tr.SeedType.Point2 = [0.09, 0.06, -0.45]
    tr.SeedType.Resolution = 24
    tr.Vectors = ['CELLS', 'U']
    tr.IntegrationStepUnit = 'Length'
    tr.IntegrationDirection = 'FORWARD'
    tr.IntegratorType = 'Runge-Kutta 2'
    tr.MaximumStreamlineLength = 1.1
    tr.InitialStepLength = 0.002
    tr.TerminalSpeed = 1e-6
    tr.UpdatePipeline()
    v = make_view()
    d = Show(tr, v)
    ColorBy(d, ('POINTS', 'U', 'Magnitude'))
    lut = jet_lut()
    lut.RescaleTransferFunction(0.0, 22.0)
    d.LookupTable = lut
    d.LineWidth = 2.2
    add_scalar_bar(v, lut, '|U| [m/s]')
    patches = read_patches()
    show_body(v, patches)
    iso_camera(v, zoom)
    SaveScreenshot(fname, v, ImageResolution=[1400, 1000])
    Delete(v)

zoom_up = {'deployed': 1.55, 'stowed': 2.2, 'fin': 2.6}[cfg]
slice_fig('U', '|U| [m/s]', (0.0, 22.0), prefix + '_slice_U.png', zoom_up)
slice_fig('p', 'p [m²/s²]', (-450.0, 250.0), prefix + '_slice_p.png', zoom_up)
surf_fig((-450.0, 250.0), prefix + '_surf_p.png', 1.05)
mesh_fig(prefix + '_mesh.png', zoom_up * 1.2)
stream_fig(prefix + '_stream.png', 1.05)
print('DONE render_vtk', prefix)