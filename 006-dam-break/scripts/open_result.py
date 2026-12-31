"""Your finished run in ParaView: blue is water, dark is air.
Run in this folder, after ./Allrun:
Window:  paraview --script=scripts/open_result.py                    the newest run, then press Play
Choose:  RUN=quick paraview --script=scripts/open_result.py
Picture: RUN=full pvpython scripts/open_result.py picture            saves runs/full/water.png
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython"""
import os, sys, glob
from paraview.simple import *

name = os.environ.get("RUN")
if not name:
    done = sorted(glob.glob("runs/*/water.foam"), key=os.path.getmtime)
    if not done: sys.exit("No finished run found. Run this in the 006-dam-break folder, after ./Allrun")
    name = done[-1].split(os.sep)[1]
CASE = os.path.join(os.getcwd(), "runs", name, "water.foam")
if not os.path.exists(CASE): sys.exit(f"There is no finished run in runs/{name}.")
PICTURE = len(sys.argv) > 1 and sys.argv[1] == "picture"

view = GetActiveViewOrCreate("RenderView")
if PICTURE: view.ViewSize = [1920, 1080]
view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [0.05, 0.07, 0.11]
view.OrientationAxesVisibility = 0

run = OpenFOAMReader(registrationName="Dam break", FileName=CASE)
run.CaseType = "Decomposed Case"                     # the run is split between the cores, and stays that way
run.MeshRegions = ["internalMesh"]
run.CellArrays = ["alpha.water"]
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
scene.AnimationTime = min(scene.TimeKeeper.TimestepValues, key=lambda t: abs(t - 0.3)) if PICTURE else 0
run.UpdatePipeline(scene.AnimationTime)

show = Show(run, view)
show.Representation = "Surface"
show.Ambient, show.Diffuse, show.Specular = 1, 0, 0  # plain colors, no shading
ColorBy(show, ("CELLS", "alpha.water"))
lut = GetColorTransferFunction("alpha.water")
lut.AutomaticRescaleRangeMode = "Never"
lut.RGBPoints = [0, 0.07, 0.11, 0.18,  0.5, 0.78, 0.91, 1,  1, 0.20, 0.50, 0.91]
lut.ColorSpace = "RGB"
lut.RescaleTransferFunction(0, 1)                    # 0 is air, 1 is water
bar = GetScalarBar(lut, view)
bar.Title = "Water (1) and air (0)"
bar.ComponentTitle = ""
bar.AutomaticLabelFormat = 0
bar.LabelFormat = bar.RangeLabelFormat = "{:.1f}"
bar.TitleColor = bar.LabelColor = [1, 1, 1]
bar.Orientation = "Horizontal"
bar.WindowLocation = "Any Location"
bar.Position = [0.33, 0.03]
bar.ScalarBarLength = 0.34
show.SetScalarBarVisibility(view, True)

Render(view)
view.InteractionMode = "2D"
view.CameraParallelProjection = 1
view.CameraViewUp = [0, 1, 0]
view.CameraFocalPoint = [0.292, 0.26, 0.005]         # the tank is 0.584 m wide and high
view.CameraPosition = [0.292, 0.26, 5]
view.CameraParallelScale = 0.35
Render(view)
if PICTURE:
    out = os.path.join("runs", name, "water.png")
    SaveScreenshot(out, view)
    print("Saved", out)
