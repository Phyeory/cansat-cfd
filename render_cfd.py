"""Render reference-style CFD figures of an OpenFOAM case with ParaView (pvbatch).

usage: pvbatch render_cfd.py CASE_DIR OUT_PREFIX CONFIG
  CASE_DIR  e.g. cases/deployed      (needs a CASE.foam stub and time dirs)
  OUT_PREFIX e.g. figs/deployed
  CONFIG    deployed | stowed | fin   (controls fin patch list / camera)

Figures:  _slice_U.png   vertical x-z slice of |U| (jet palette, body dark blue)
          _surf_p.png   surface pressure coefficient Cp on body+fins (3-D)
          _mesh.png     mesh slice with cell edges (the 'mesh undergoing CFD')
          _stream.png   3-D streamlines seeded upstream, coloured by |U|
          _slice_p.png  pressure slice through the symmetry plane
"""
import sys, os
from paraview.simple import *

case, prefix, cfg = sys.argv[1], sys.argv[2], sys.argv[3]
walls = ['fin'] if cfg == 'fin' else ['vessel', 'fin', 'servo']
W, H = 1400, 1000

def jet_lut():
    lut = GetColorTransferFunction()
    lut.ApplyPreset('Rainbow Desaturated', True) if False else None
    # classic CFD 'jet': blue -> cyan -> green -> yellow -> red
    lut.RGBPoints = [0.0, 0.0, 0.0, 1.0, 0.125, 0.0, 0.0, 1.0, 0.375, 0.0, 1.0, 1.0,
                     0.625, 0.0, 1.0, 0.0, 0.875, 1.0, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0]
    lut.VectorMode = 'Magnitude'
    lut.NanColor = [0.6, 0.6, 0.6]
    return lut

def make_view(bg=(0.93, 0.95, 0.98)):
    v = CreateView('RenderView')
    v.ViewSize = [W, H]
    v.Background = bg
    v.OrientationAxesVisibility = 1
    v.OrientationAxesLabelColor = [0.1, 0.1, 0.1]
    v.UseLight = 1
    v.LightSwitch = 1
    return v

def show_body(v, reader, color=(0.08, 0.1, 0.75), edges=False):
    for w in walls:
        reader.MeshPatchStatus(w) if hasattr(reader, 'MeshPatchStatus') else None
    d = Show(reader, v)
    d.Representation = 'Surface With Edges' if edges else 'Surface'
    d.ColorArrayName = [None, '']
    d.DiffuseColor = color
    d.AmbientColor = color
    d.SpecularColor = [0.3, 0.3, 0.3]
    d.SpecularPower = 30
    d.EdgeColor = [0.02, 0.02, 0.2]
    d.LineWidth = 1.0
    d.Opacity = 1.0
    return d

# --- reader -----------------------------------------------------------------
foam = os.path.join(case, os.path.basename(os.path.normpath(case)) + '.foam')
open(foam, 'a').close()
reader = OpenFOAMReader(FileName=foam)
reader.MeshRegions = ['internalMesh'] + walls
reader.DecomposePolyhedra = 0
reader.SkipZeroTime = 1
reader.Refresh()
ts = reader.TimestepValues
reader.UpdatePipeline(time=ts[-1])
print('times', ts, 'using', ts[-1])

def set_patches_internal():
    st = list(reader.MeshPatchStatus)
    names = list(reader.MeshRegions)
    for i, n in enumerate(names):
        st[i] = 1 if n == 'internalMesh' else 0
    reader.MeshPatchStatus = st

def set_patches_walls():
    st = list(reader.MeshPatchStatus)
    names = list(reader.MeshRegions)
    for i, n in enumerate(names):
        st[i] = 1 if n in walls else 0
    reader.MeshPatchStatus = st

# --- 1. slice of |U| (x-z plane through the axis) ---------------------------
def slice_fig(field, name, lmin, lmax, fname):
    set_patches_internal()
    sl = Slice(Input=reader)
    sl.SliceType = 'Plane'
    sl.SliceType.Origin = [0.0, 0.0, 0.0516]
    sl.SliceType.Normal = [0.0, 1.0, 0.0]
    sl.SliceType.OffsetMode = 0
    v = make_view()
    d = Show(sl, v)
    d.Representation = 'Surface'
    lut = jet_lut()
    lut.DataRange = [lmin, lmax]
    d.LookupTable = lut
    d.ColorArrayName = field
    ColorBy(d, field)
    d.SetLookupTable(lut)
    # body on top in dark blue
    set_patches_walls()
    b = show_body(v, reader)
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 0.05); cam.SetPosition(0.0, -1.2, 0.05); cam.SetViewUp(0, 0, 1)
    v.ResetCamera()
    cam.Zoom(1.6 if cfg != 'deployed' else 1.1)
    sb = CreateScalarBarAspect(ColorTransferFunction=lut)
    sb.Title = name
    sb.WindowLocation = 'Any Location'
    sb.Position = [0.02, 0.12]
    sb.ScalarBarLength = 0.75
    sb.ScalarBarThickness = 22
    sb.AutoOrient = 0
    sb.Orientation = 'Vertical'
    sb.TitleColor = [0.05, 0.05, 0.05]
    sb.LabelColor = [0.05, 0.05, 0.05]
    sb.AutomaticLabels = 1
    v.Representations.append(d)
    SaveScreenshot(fname, v, ImageResolution=[W, H])
    Delete(sl); Delete(v)

# --- 2. surface pressure (3-D) ----------------------------------------------
def surf_fig(field, name, lmin, lmax, fname, view='iso'):
    set_patches_walls()
    v = make_view()
    d = show_body(v, reader)
    lut = jet_lut(); lut.DataRange = [lmin, lmax]
    d.LookupTable = lut
    d.ColorArrayName = field
    ColorBy(d, field)
    d.SetLookupTable(lut)
    cam = v.GetActiveCamera()
    f = [0.0, 0.0, 0.05]
    if view == 'iso':
        cam.SetPosition(0.35, -0.45, 0.35)
    elif view == 'top':
        cam.SetPosition(0.0, 0.0, 0.9); cam.SetViewUp(0, 1, 0)
    else:
        cam.SetPosition(0.0, -0.9, 0.05)
    cam.SetFocalPoint(*f); cam.SetViewUp(cam.GetViewUp())
    v.ResetCamera(); cam.Zoom(1.15)
    sb = CreateScalarBarAspect(ColorTransferFunction=lut)
    sb.Title = name; sb.WindowLocation = 'Any Location'; sb.Position = [0.02, 0.12]
    sb.ScalarBarLength = 0.75; sb.ScalarBarThickness = 22; sb.AutoOrient = 0
    sb.TitleColor = [0.05, 0.05, 0.05]; sb.LabelColor = [0.05, 0.05, 0.05]
    SaveScreenshot(fname, v, ImageResolution=[W, H])
    Delete(v)

# --- 3. mesh slice ------------------------------------------------------------
def mesh_fig(fname):
    set_patches_internal()
    sl = Slice(Input=reader)
    sl.SliceType = 'Plane'
    sl.SliceType.Origin = [0.0, 0.0, 0.0516]
    sl.SliceType.Normal = [0.0, 1.0, 0.0]
    v = make_view(bg=(1, 1, 1))
    d = Show(sl, v)
    d.Representation = 'Surface With Edges'
    d.ColorArrayName = [None, '']
    d.DiffuseColor = [0.86, 0.9, 1.0]
    d.AmbientColor = [0.86, 0.9, 1.0]
    d.EdgeColor = [0.15, 0.2, 0.6]
    d.LineWidth = 0.6
    set_patches_walls()
    b = show_body(v, reader, color=(0.08, 0.1, 0.75), edges=True)
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 0.05); cam.SetPosition(0.0, -1.2, 0.05); cam.SetViewUp(0, 0, 1)
    v.ResetCamera(); cam.Zoom(3.2 if cfg != 'deployed' else 2.0)
    SaveScreenshot(fname, v, ImageResolution=[W, H])
    Delete(sl); Delete(v)

# --- 4. streamlines -----------------------------------------------------------
def stream_fig(fname):
    set_patches_internal()
    sl = Slice(Input=reader)
    sl.SliceType = 'Plane'; sl.SliceType.Origin = [0.0, 0.0, 0.0516]; sl.SliceType.Normal = [0.0, 1.0, 0.0]
    seed = PointSource(NumberOfPoints=40, Center=[0.0, 0.0, -0.32], Radius=0.14)
    seed.PointType = 'Uniform Random Distribution'
    stl = StreamTracer(Input=sl, SeedSource=seed)
    stl.IntegrationDirection = 'Both'
    stl.IntegratorType = 'Runge-Kutta 2'
    stl.MaximumStreamlineLength = 1.2
    stl.InitialStepLength = 0.002
    stl.TerminationSpeed = 1e-6
    v = make_view()
    d = Show(stl, v)
    lut = jet_lut()
    d.LookupTable = lut
    d.ColorArrayName = ['POINTS', 'U']
    ColorBy(d, ('POINTS', 'U'))
    d.SetLookupTable(lut)
    d.LineWidth = 2.5
    set_patches_walls()
    b = show_body(v, reader)
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 0.05); cam.SetPosition(0.0, -1.2, 0.05); cam.SetViewUp(0, 0, 1)
    v.ResetCamera(); cam.Zoom(1.2)
    sb = CreateScalarBarAspect(ColorTransferFunction=lut)
    sb.Title = '|U| [m/s]'; sb.WindowLocation = 'Any Location'; sb.Position = [0.02, 0.12]
    sb.ScalarBarLength = 0.75; sb.ScalarBarThickness = 22
    SaveScreenshot(fname, v, ImageResolution=[W, H])
    Delete(stl); Delete(seed); Delete(sl); Delete(v)

os.makedirs(os.path.dirname(prefix) or '.', exist_ok=True)
slice_fig(['POINTS', 'U'], '|U| [m/s]', 0.0, 20.0, prefix + '_slice_U.png')
slice_fig(['POINTS', 'p'], 'p [m^2/s^2]', -150.0, 250.0, prefix + '_slice_p.png')
surf_fig(['POINTS', 'p'], 'p [m^2/s^2]', -150.0, 250.0, prefix + '_surf_p.png', 'iso')
surf_fig(['POINTS', 'p'], 'p [m^2/s^2]', -150.0, 250.0, prefix + '_surf_p_top.png', 'top')
mesh_fig(prefix + '_mesh.png')
stream_fig(prefix + '_stream.png')
print('DONE render', prefix)
