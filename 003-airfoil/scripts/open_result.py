"""One finished angle in ParaView: flow speed or pressure around the airfoil, always on the same color scale.
Run in this folder, after ./Allrun:
Window:  paraview --script=scripts/open_result.py                    the newest run, colored by speed
Choose:  ANGLE=18 SHOW=pressure paraview --script=scripts/open_result.py
Picture: ANGLE=10 pvpython scripts/open_result.py picture            saves runs/10/speed.png
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython
Use ANGLE=25-moving for the moving run, then press Play."""
import os, sys, glob
from paraview.simple import *

name = os.environ.get("ANGLE")
if not name:
    done = sorted(glob.glob("runs/*/airfoil.foam"), key=os.path.getmtime)
    if not done: sys.exit("No finished run found. Run this in the 003-airfoil folder, after ./Allrun 10")
    name = done[-1].split(os.sep)[1]
CASE = os.path.join(os.getcwd(), "runs", name, "airfoil.foam")
if not os.path.exists(CASE): sys.exit(f"There is no finished run in runs/{name}.")
PRESSURE = os.environ.get("SHOW", "speed").startswith("p")
PICTURE = len(sys.argv) > 1 and sys.argv[1] == "picture"
moving = name.endswith("moving")

view = GetActiveViewOrCreate("RenderView")
if PICTURE: view.ViewSize = [1920, 1080]
view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [0.04, 0.08, 0.13]
view.OrientationAxesVisibility = 0

run = OpenFOAMReader(registrationName="Angle " + name, FileName=CASE)
run.CaseType = "Decomposed Case" if moving else "Reconstructed Case"
run.MeshRegions = ["internalMesh"]
run.CellArrays = ["U", "p"]
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
scene.GoToLast()                                     # the finished flow; the starting files hold no result yet
run.UpdatePipeline(scene.AnimationTime)
smooth = CellDatatoPointData(registrationName="Smooth colors", Input=run)
calc = Calculator(registrationName="Pressure coefficient" if PRESSURE else "Speed", Input=smooth)
calc.AttributeType = "Point Data"
calc.ResultArrayName = "Result"
calc.Function = "2*p" if PRESSURE else "mag(U)"      # the wind speed is 1, so the pressure coefficient is 2p

show = Show(calc, view)
show.Representation = "Surface"
show.Ambient, show.Diffuse, show.Specular = 1, 0, 0   # plain colors, no shading
ColorBy(show, ("POINTS", "Result"))
lut = GetColorTransferFunction("Result")
lut.AutomaticRescaleRangeMode = "Never"
lut.ColorSpace = "RGB"
if PRESSURE:
    lut.RGBPoints = [-3, .56, .86, 1,  -1.5, .18, .56, .94,  -.5, .09, .29, .54,  0, .04, .08, .13,  .35, .48, .15, .20,  1, 1, .48, .41]
else:
    lut.RGBPoints = [0, .04, .05, .11,  .4, .05, .14, .20,  .8, .08, .25, .29,  1, .14, .35, .37,  2, .80, .85, .57]
bar = GetScalarBar(lut, view)
bar.Title = "Pressure coefficient" if PRESSURE else "Speed / wind speed"
bar.ComponentTitle = ""
bar.AutomaticLabelFormat = 0
bar.LabelFormat = bar.RangeLabelFormat = "{:.1f}"
bar.TitleColor = bar.LabelColor = [1, 1, 1]
bar.Orientation = "Horizontal"
bar.WindowLocation = "Any Location"
bar.Position = [0.33, 0.04]
bar.ScalarBarLength = 0.34
show.SetScalarBarVisibility(view, True)

Render(view)                 # the first picture shows the whole mesh, then the camera moves in
view.InteractionMode = "2D"
view.CameraParallelProjection = 1
view.CameraViewUp = [0, 1, 0]
# the camera looks straight at the 2D flow; the wing is one chord long
view.CameraFocalPoint = [0.7, 0, 0.5]
view.CameraPosition = [0.7, 0, 10]
view.CameraParallelScale = 0.75
Render(view)
if PICTURE:
    out = os.path.join("runs", name, ("pressure" if PRESSURE else "speed") + ".png")
    SaveScreenshot(out, view)
    print("Saved", out)
