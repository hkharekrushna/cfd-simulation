"""Sphere result in ParaView: the hairpin vortices, colored by their spin along the flow,
with a slice of the flow speed behind them.
Run in the case folder, after the solver:
Window:  paraview --script=scripts/open_result.py
Picture: pvpython scripts/open_result.py picture
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython
To make the wake easier to see, the vortex surface is smoothed, hidden close to the sphere,
and faded out at the far end. README.md shows how to draw the plain surface yourself."""
import os, sys
from paraview.simple import *

CASE = os.path.join(os.getcwd(), "sphere.foam")
if not os.path.isdir("processor0") and not os.path.isdir("150"):
    sys.exit("No result found. Run this in the case folder, after the solver.")
open(CASE, "a").close()                    # the empty file that ParaView opens
PICTURE = len(sys.argv) > 1 and sys.argv[1] == "picture"
FMT = "{:.1f}"
view = GetActiveViewOrCreate("RenderView")
if PICTURE:
    view.ViewSize = [1920, 1080]

# ---------- the saved result ----------
run = OpenFOAMReader(registrationName="Saved result", FileName=CASE)
run.CaseType = "Decomposed Case" if os.path.isdir("processor0") else "Reconstructed Case"
run.MeshRegions = ["internalMesh"]
run.CellArrays = ["U"]
run.Createcelltopointfiltereddata = 0
joined = MergeBlocks(registrationName="One mesh", Input=run)
wake = ExtractCellsByRegion(registrationName="Wake only", Input=joined)
wake.IntersectWith = "Box"
wake.IntersectWith.Position = [-1, -3.4, -2.6]
wake.IntersectWith.Length = [15, 6.4, 5.2]
wake.Extractintersected = 1
clean = CleantoGrid(registrationName="Wake cleaned", Input=wake)

# ---------- hairpins: a surface of constant Q (0.003) on an even grid ----------
hair = ProgrammableFilter(registrationName="Hairpin vortices", Input=clean)
hair.OutputDataSetType = "vtkPolyData"
hair.Script = r'''
import builtins, numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy, numpy_to_vtk
LEVEL, H, LO, HI, FADE, SPECKS = 0.003, 0.04, (0.0, -2.4, -1.6), (13.0, 2.0, 1.6), 0.9, 40

def ramp(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)

def blur(f, s):
    k = np.arange(-int(4 * s) - 1, int(4 * s) + 2)
    w = np.exp(-0.5 * (k / s) ** 2); w /= w.sum()
    for ax in range(3):
        p = [(0, 0)] * f.ndim; p[ax] = (len(k) // 2,) * 2
        q = np.pad(f, p, mode="edge"); out = np.zeros_like(f)
        for i, wi in enumerate(w):
            c = [slice(None)] * f.ndim; c[ax] = slice(i, i + f.shape[ax]); out += wi * q[tuple(c)]
        f = out
    return f

mesh = vtk.vtkUnstructuredGrid(); mesh.ShallowCopy(self.GetInputDataObject(0, 0))
cen = vtk.vtkCellCenters(); cen.SetInputData(mesh); cen.VertexCellsOff(); cen.Update()
c = numpy_to_vtk(vtk_to_numpy(cen.GetOutput().GetPoints().GetData()), deep=1)
c.SetName("centre"); mesh.GetCellData().AddArray(c)
c2p = vtk.vtkCellDataToPointData(); c2p.SetInputData(mesh); c2p.Update()
g = c2p.GetOutput()
pts = vtk.vtkPoints(); pts.SetData(g.GetPointData().GetArray("centre")); g.SetPoints(pts)
n = [int(round((HI[i] - LO[i]) / H)) + 1 for i in range(3)]
img = vtk.vtkImageData(); img.SetDimensions(n); img.SetOrigin(LO); img.SetSpacing(H, H, H)
pr = vtk.vtkProbeFilter(); pr.SetInputData(img); pr.SetSourceData(g); pr.PassPointArraysOff(); pr.Update()
grid = pr.GetOutput()
U = vtk_to_numpy(grid.GetPointData().GetArray("U")).reshape(n[2], n[1], n[0], 3).astype(np.float64)
U = blur(U, 1.8)
G = [[np.gradient(U[..., i], H, axis=2 - j) for j in range(3)] for i in range(3)]
Q = -0.5 * builtins.sum(G[i][j] * G[j][i] for i in range(3) for j in range(3))
wx, wy, wz = G[2][1] - G[1][2], G[0][2] - G[2][0], G[1][0] - G[0][1]
z, y, x = np.meshgrid(*[LO[i] + H * np.arange(n[i]) for i in (2, 1, 0)], indexing="ij")
legs = blur(ramp(np.abs(wx) / (np.sqrt(wx**2 + wy**2 + wz**2) + 1e-9), 0.35, 0.65), 2.0)
Q = Q * (1 - (1 - ramp(x, 1.9, 2.6)) * (1 - legs)) * ramp(x, 0.85, 1.15)
Q[x**2 + y**2 + z**2 < 0.56**2] = -1
Q = Q * (1 - ramp(x, HI[0] - FADE, HI[0]))
for f, name in ((Q, "Q"), (wx, "Spin")):
    arr = numpy_to_vtk(f.astype(np.float32).ravel(), deep=1); arr.SetName(name)
    grid.GetPointData().AddArray(arr)
grid.GetPointData().SetActiveScalars("Q")
con = vtk.vtkFlyingEdges3D(); con.SetInputData(grid); con.SetValue(0, LEVEL)
con.ComputeNormalsOff(); con.InterpolateAttributesOn(); con.Update()
big = vtk.vtkPolyDataConnectivityFilter(); big.SetInputData(con.GetOutput())
big.SetExtractionModeToAllRegions(); big.ColorRegionsOn(); big.Update()
sizes = vtk_to_numpy(big.GetRegionSizes())
big.SetExtractionModeToSpecifiedRegions()
for i, s in enumerate(sizes):
    if s > SPECKS:
        big.AddSpecifiedRegion(i)
big.Update()
fair = vtk.vtkWindowedSincPolyDataFilter(); fair.SetInputData(big.GetOutput())
fair.SetNumberOfIterations(30); fair.SetPassBand(0.03); fair.NormalizeCoordinatesOn()
fair.BoundarySmoothingOff(); fair.Update()
nor = vtk.vtkPolyDataNormals(); nor.SetInputData(fair.GetOutput()); nor.SplittingOff(); nor.Update()
self.GetOutputDataObject(0).ShallowCopy(nor.GetOutput())
'''

# ---------- speed slice, sphere, incoming flow, inlet ----------
cut = Slice(registrationName="Slice", Input=joined)
cut.SliceType = "Plane"; cut.SliceType.Origin = [0, 0, 0.001]; cut.SliceType.Normal = [0, 0, 1]
speed = CellDatatoPointData(registrationName="Speed slice", Input=cut)
ball = Sphere(registrationName="Sphere", Radius=0.5, ThetaResolution=160, PhiResolution=160)
rake = Line(registrationName="Arrow positions", Point1=[-3.0, -1.2, 0], Point2=[-3.0, 1.2, 0], Resolution=4)
flow = Glyph(registrationName="Incoming flow", Input=rake, GlyphType="Arrow")
flow.OrientationArray = ["POINTS", "No orientation array"]; flow.ScaleArray = ["POINTS", "No scale array"]
flow.ScaleFactor = 1.5; flow.GlyphMode = "All Points"
flow.GlyphType.TipRadius = 0.09; flow.GlyphType.ShaftRadius = 0.03; flow.GlyphType.TipLength = 0.28
label = Text(registrationName="Flow label", Text="Flow in, 1 m/s")
inlet = Plane(registrationName="Inlet", Origin=[-12, -10, -10], Point1=[-12, 10, -10], Point2=[-12, -10, 10])
inlab = Text(registrationName="Inlet label", Text="Inlet")

# ---------- time: play the frames saved from t = 120 ----------
run.UpdatePipelineInformation()
times = [t for t in run.TimestepValues if t > 0]
if not times:
    sys.exit("The run has not saved a result yet.")
show = min(times, key=lambda t: abs(t - 147.6))     # the moment shown in the video
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
scene.PlayMode = "Snap To TimeSteps"
scene.StartTime, scene.EndTime = min([t for t in times if t >= 120] or times), times[-1]
scene.AnimationTime = show
view.ViewTime = show

# ---------- look ----------
view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [0.045, 0.065, 0.12]
view.OrientationAxesVisibility = 1
d = Show(speed, view); d.Representation = "Surface"; d.Opacity = 0.45
ColorBy(d, ("POINTS", "U", "Magnitude"))
lut = GetColorTransferFunction("U"); lut.ColorSpace = "RGB"
lut.RGBPoints = [0, 0.04, 0.04, 0.10, 0.4, 0.05, 0.17, 0.24, 0.8, 0.10, 0.36, 0.40,
                 1.0, 0.20, 0.52, 0.52, 1.2, 0.88, 0.93, 0.62]      # dark = slow, light = fast
d.Ambient = 0.6; d.Diffuse = 0.4
d.SetScalarBarVisibility(view, True)
bar = GetScalarBar(lut, view); bar.Title = "Flow speed (m/s)"; bar.ComponentTitle = ""
bar.TitleColor = bar.LabelColor = [1, 1, 1]; bar.TitleFontSize = 15; bar.LabelFontSize = 14
bar.AutomaticLabelFormat = 0; bar.LabelFormat = bar.RangeLabelFormat = FMT
bar.Orientation = "Horizontal"; bar.WindowLocation = "Any Location"
bar.Position = [0.36, 0.05]; bar.ScalarBarLength = 0.28
v = Show(hair, view); v.Representation = "Surface"
ColorBy(v, ("POINTS", "Spin")); v.SetScalarBarVisibility(view, False)
ls = GetColorTransferFunction("Spin"); ls.ColorSpace = "RGB"
ls.RGBPoints = [-1.0, 0.03, 0.22, 0.85, -0.25, 0.25, 0.55, 1.0, 0, 0.93, 0.93, 0.95,
                0.25, 1.0, 0.42, 0.32, 1.0, 0.80, 0.04, 0.06]
v.Specular = 0.3
b = Show(ball, view); b.ColorArrayName = ["POINTS", ""]; b.DiffuseColor = b.AmbientColor = [0.95, 0.50, 0.16]; b.Specular = 0.3
a = Show(flow, view); a.ColorArrayName = ["POINTS", ""]; a.DiffuseColor = a.AmbientColor = [1, 1, 1]; a.Ambient = 0.4
i = Show(inlet, view); i.Representation = "Surface"; i.ColorArrayName = ["POINTS", ""]
i.DiffuseColor = i.AmbientColor = [0.3, 0.85, 1.0]; i.Opacity = 0.25; i.Ambient = 0.6
for src, pos in ((label, [-2.3, 1.75, 1.2]), (inlab, [-12, 10.5, 0])):
    t = Show(src, view); t.TextPropMode = "Billboard 3D Text"; t.BillboardPosition = pos
    t.FontSize = 22; t.Color = [1, 1, 1]; t.Bold = 1; t.Justification = "Center"
for src in (run, joined, wake, clean, cut, rake):
    Hide(src, view)
SetActiveSource(hair)
Render(view)                               # the first render resets the camera
w, h = view.ViewSize                       # step back if the window is narrow
far = 1.85 * h / w if w < 1.85 * h else 1.0
view.CameraPosition = [4.4 - 5.4 * far, 6.5 * far, 17.0 * far]
view.CameraFocalPoint, view.CameraViewUp = [4.4, 0, 0], [0, 1, 0]
view.CameraViewAngle = 30; view.CenterOfRotation = [4, 0, 0]
Render(view)
if PICTURE:
    os.makedirs("pictures", exist_ok=True)
    SaveScreenshot("pictures/hairpins.png", view, ImageResolution=[1920, 1080])
