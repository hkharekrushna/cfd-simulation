"""Cylinder result in ParaView: vorticity on top, speed below.
Run in the case folder, after the solver:
Window:  paraview --script=scripts/open_result.py
Picture: pvpython scripts/open_result.py picture
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython"""
import os, sys
from paraview.simple import *
case = os.getcwd()
open(case + '/cylinder.foam', 'a').close()   # the empty file that ParaView opens
r = OpenFOAMReader(registrationName='cylinder', FileName=case + '/cylinder.foam')
r.MeshRegions = ['internalMesh']; r.Createcelltopointfiltereddata = 1
r.UpdatePipelineInformation(); t = list(r.TimestepValues)
scene = GetAnimationScene(); scene.UpdateAnimationUsingDataTimeSteps(); scene.AnimationTime = t[-1]
s = Slice(registrationName='middle plane', Input=r); s.SliceType.Normal = [0, 0, 1]; s.SliceType.Origin = [0, 0, 0]
UpdatePipeline(time=t[-1], proxy=s)
def view(name, comp, lo, hi, preset, title):
    v = CreateView('RenderView'); v.OrientationAxesVisibility = 0; v.UseColorPaletteForBackground = 0; v.Background = [1, 1, 1]
    d = Show(s, v); d.Representation = 'Surface'; ColorBy(d, ('POINTS', name, comp), True)
    c = GetColorTransferFunction(name, d, separate=True); c.ApplyPreset(preset, True); c.RescaleTransferFunction(lo, hi)
    d.SetScalarBarVisibility(v, True); b = GetScalarBar(c, v)
    b.Title = title; b.ComponentTitle = ''; b.TitleColor = b.LabelColor = [0, 0, 0]
    v.CameraParallelProjection = 1; v.CameraPosition = [8, 0, 50]; v.CameraFocalPoint = [8, 0, 0]; v.CameraViewUp = [0, 1, 0]; v.CameraParallelScale = 4
    v.ViewTime = t[-1]; return v
a = view('vorticity', 'Z', -3, 3, 'Cool to Warm', 'Vorticity')
b = view('U', 'Magnitude', 0, 1.4, 'Viridis', 'Speed')
if len(sys.argv) > 1 and sys.argv[1] == 'picture':
    os.makedirs(case + '/pictures', exist_ok=True)
    for v, n in ((a, 'vorticity'), (b, 'speed')):
        v.ViewSize = [1920, 800]; SaveScreenshot(f'{case}/pictures/result_{n}.png', v, ImageResolution=[1920, 800])
else:
    l = CreateLayout('Cylinder'); l.SplitVertical(0, 0.5); l.AssignView(1, a); l.AssignView(2, b); SetActiveView(a); Render(a); Render(b)
