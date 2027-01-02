"""Your finished run in ParaView. Left: liquid fraction (blue solid, red liquid). Right: temperature.
Run in this folder, after ./Allrun:
Window:  paraview --script=scripts/open_result.py                    the newest run, then press Play
Choose:  RUN=quick paraview --script=scripts/open_result.py
Picture: RUN=quick MINUTE=72 pvpython scripts/open_result.py picture   saves runs/quick/melting.png
On a Mac, both programs are inside the app: /Applications/ParaView-<version>.app/Contents/MacOS/paraview
and /Applications/ParaView-<version>.app/Contents/bin/pvpython"""
import os, sys, glob
from paraview.simple import *

name = os.environ.get("RUN")
if not name:
    done = sorted(glob.glob("runs/*/melting.foam"), key=os.path.getmtime)
    if not done: sys.exit("No finished run found. Run this in the 008-pcm-melting folder, after ./Allrun")
    name = done[-1].split(os.sep)[1]
CASE = os.path.join(os.getcwd(), "runs", name, "melting.foam")
if not os.path.exists(CASE): sys.exit(f"There is no finished run in runs/{name}.")
PICTURE = len(sys.argv) > 1 and sys.argv[1] == "picture"

view = GetActiveViewOrCreate("RenderView")
if PICTURE: view.ViewSize = [1920, 1080]
view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [0.05, 0.07, 0.11]
view.OrientationAxesVisibility = 0

run = OpenFOAMReader(registrationName="PCM melting", FileName=CASE)
run.CaseType = "Decomposed Case"                     # the run is split between the cores, and stays that way
run.MeshRegions = ["internalMesh"]
run.CellArrays = ["T", "melting:alpha1"]
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
times = list(scene.TimeKeeper.TimestepValues)
minute = float(os.environ.get("MINUTE", 72))
# the liquid fraction is not saved at time 0, so start with the first saved minute
scene.AnimationTime = min(times, key=lambda t: abs(t - 60 * minute)) if PICTURE else next((t for t in times if t > 0), 0)
run.UpdatePipeline(scene.AnimationTime)
beside = Transform(registrationName="Temperature, beside it", Input=run)
beside.Transform = "Transform"
beside.Transform.Translate = [0.065, 0, 0]

for src, field, title, low, high, x in ((run, "melting:alpha1", "Liquid fraction", 0, 1, 0.08),
                                        (beside, "T", "Temperature (K)", 298.15, 343.15, 0.82)):
    show = Show(src, view)
    show.Representation = "Surface"
    show.Ambient, show.Diffuse, show.Specular = 1, 0, 0  # plain colors, no shading
    ColorBy(show, ("CELLS", field))
    lut = GetColorTransferFunction(field)
    lut.AutomaticRescaleRangeMode = "Never"
    if field == "T":
        for preset in ("Inferno", "Inferno (matplotlib)"):   # the name depends on the ParaView version
            try:
                if lut.ApplyPreset(preset, True) is not False: break
            except RuntimeError: pass
        lut.RescaleTransferFunction(low, high)
    else:
        lut.ColorSpace = "RGB"
        lut.RGBPoints = [0, 0.15, 0.33, 0.66, 1, 0.78, 0.20, 0.17]
    bar = GetScalarBar(lut, view)
    bar.Title, bar.ComponentTitle = title, ""
    bar.TitleColor = bar.LabelColor = [1, 1, 1]
    bar.Orientation = "Vertical"
    bar.WindowLocation = "Any Location"
    bar.Position = [x, 0.25]
    bar.ScalarBarLength = 0.45
    bar.AddRangeLabels = 0
    show.SetScalarBarVisibility(view, True)

Render(view)
view.InteractionMode = "2D"
view.CameraParallelProjection = 1
view.CameraViewUp = [0, 1, 0]
view.CameraFocalPoint = [0.0575, 0.06, 0]            # two boxes, each 0.05 m wide and 0.12 m high
view.CameraPosition = [0.0575, 0.06, 1]
view.CameraParallelScale = 0.068
Render(view)
if PICTURE:
    out = os.path.join("runs", name, "melting.png")
    SaveScreenshot(out, view)
    print("Saved", out)
