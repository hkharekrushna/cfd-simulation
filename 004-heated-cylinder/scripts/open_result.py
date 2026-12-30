"""The temperature around the heated cylinder in ParaView. Run in this folder, after ./Allrun:
Window:  paraview --script=scripts/open_result.py          then press Play
Picture: pvpython scripts/open_result.py picture            saves temperature.png
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython"""
import os, sys
from paraview.simple import *

CASE = os.path.join(os.getcwd(), "heated-cylinder.foam")
if not os.path.isdir("processor0"): sys.exit("No run found. Start ParaView from the 004-heated-cylinder folder, after ./Allrun")
if not os.path.exists(CASE): open(CASE, "w").close()
PICTURE = len(sys.argv) > 1 and sys.argv[1] == "picture"

view = GetActiveViewOrCreate("RenderView")
if PICTURE: view.ViewSize = [1920, 1080]
view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [0.87, 0.88, 0.91]                 # the cylinder is a hole in the mesh, so it shows this color
view.OrientationAxesVisibility = 0

run = OpenFOAMReader(registrationName="Heated cylinder", FileName=CASE)
run.CaseType = "Decomposed Case"                     # reads the processor folders directly
run.MeshRegions = ["internalMesh"]
run.CellArrays = ["T"]
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
scene.GoToLast()
run.UpdatePipeline(scene.AnimationTime)
smooth = CellDatatoPointData(registrationName="Smooth colors", Input=run)

show = Show(smooth, view)
show.Representation = "Surface"
show.Ambient, show.Diffuse, show.Specular = 1, 0, 0   # plain colors, no shading
ColorBy(show, ("POINTS", "T"))
lut = GetColorTransferFunction("T")
lut.AutomaticRescaleRangeMode = "Never"
lut.ColorSpace = "RGB"
lut.RGBPoints = [0, .02, .02, .05,  .05, .12, .04, .24,  .15, .37, .08, .43,  .3, .75, .20, .33,  .5, .94, .43, .14,  .75, .99, .71, .16,  1, .99, .98, .65]
bar = GetScalarBar(lut, view)
bar.Title = "Temperature (0 = cool air, 1 = hot surface)"
bar.ComponentTitle = ""
bar.AutomaticLabelFormat = 0
bar.LabelFormat = bar.RangeLabelFormat = "{:.2f}"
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
view.CameraFocalPoint = [5.5, 0, 0]
view.CameraPosition = [5.5, 0, 50]
view.CameraParallelScale = 4.5
Render(view)
if PICTURE:
    SaveScreenshot("temperature.png", view)
    print("Saved temperature.png")
