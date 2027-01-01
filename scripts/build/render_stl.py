import sys
from paraview.simple import *

stl = sys.argv[1]
out = sys.argv[2]
viewdir = sys.argv[3] if len(sys.argv)>3 else 'iso'

renderView1 = CreateView('RenderView')
renderView1.ViewSize = [1000, 750]
renderView1.Background = [0.9, 0.92, 0.95]
renderView1.OrientationAxesVisibility = 1

r = STLReader(FileNames=[stl])
r.UpdatePipeline()
disp = Show(r)
disp.Representation = 'Surface With Edges'
disp.DiffuseColor = [0.3, 0.45, 0.9]
disp.EdgeColor = [0.1, 0.1, 0.2]
disp.LineWidth = 1.0

cam = renderView1.GetActiveCamera()
if viewdir == 'iso':
    cam.SetPosition(-36+0.25, 27+0.25, 86+0.25); cam.SetFocalPoint(-36.84,27.48,86); cam.SetViewUp(0,0,1)
elif viewdir == 'top':
    cam.SetPosition(-36.84, 27.48, 400); cam.SetFocalPoint(-36.84,27.48,86); cam.SetViewUp(0,1,0)
elif viewdir == 'front':
    cam.SetPosition(400, 27.48, 86); cam.SetFocalPoint(-36.84,27.48,86); cam.SetViewUp(0,0,1)
elif viewdir == 'side':
    cam.SetPosition(-36.84, 400, 86); cam.SetFocalPoint(-36.84,27.48,86); cam.SetViewUp(0,0,1)
elif viewdir == 'bottom':
    cam.SetPosition(-36.84, 27.48, -300); cam.SetFocalPoint(-36.84,27.48,86); cam.SetViewUp(0,1,0)
renderView1.ResetCamera()
cam.Zoom(1.1)
SaveScreenshot(out, renderView1, ImageResolution=[1000,750])
