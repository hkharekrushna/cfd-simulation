# Hot plumes in OpenFOAM: natural convection in 2D

![Hot plumes rising and cold plumes sinking between two plates](images/plumes.png)

A layer of fluid sits between a hot plate at the bottom and a cold plate at the top. Hot plumes rise, cold plumes sink, and together they carry about 25 times more heat than still fluid would. The Rayleigh number is 100 million and the Prandtl number is 1. This is the case from [the video](https://youtu.be/e2l4yp7mPgE). The flow is also known as Rayleigh-Bénard convection.

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **[ParaView](https://www.paraview.org/download/)**, to see the flow.
- **Python 3**, only to print the heat transfer at the end. No extra packages.
- A computer with at least **four cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 131,072 | 524,288 |
| Solver time | about 50 minutes on 4 cores of a cloud computer | 2 hours 47 minutes on 12 cores of a Mac mini M6 |
| Disk space | about 1.5 GB | about 5 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
CORES=12 ./Allrun           # the command in the video: 12 cores
./Allrun                    # the same on 4 cores
./Allrun quick              # coarser mesh, 4 cores
END=20 ./Allrun quick       # only the first plumes, up to time 20
```

If you see "Permission denied", type `sh Allrun` instead. The results go into `runs/full` or `runs/quick`. `./Allclean` deletes all your runs.

### Or type each step yourself

```sh
mkdir -p runs/full && cp -R system constant runs/full/ && cp -R 0.orig runs/full/0
cd runs/full
blockMesh                                                     # build the mesh
checkMesh                                                     # test it
setExprFields                                                 # add the tiny random disturbance
decomposePar                                                  # split it into four parts
mpirun -np 4 buoyantBoussinesqPimpleFoam -parallel            # solve
touch plumes.foam                                             # the empty file that ParaView opens
```

For another number of cores, change `numberOfSubdomains` in `system/decomposeParDict` and the number after `-np`.

## What you should get

The Nusselt number tells you how much more heat crosses the layer than conduction alone would carry. It never becomes steady, so we average it from time 40 to 100. `python3 scripts/summary.py runs/full` prints it.

| | Nusselt number |
|---|---|
| Hot plate | 24.75 |
| Cold plate | 24.90 |
| Average | 24.82 |
| Average, quick mesh | 24.42 |
| Published formula, [Johnston and Doering (2009)](https://arxiv.org/abs/0811.0401) | 26.3 |

**We are about 6% below the published formula**, 0.138 × Ra^0.285. Their box has the same shape and the same Prandtl number. Two differences to keep in mind: the formula comes from plates that give a fixed amount of heat, while ours have a fixed temperature (they report that both carry the same heat at high Rayleigh numbers), and our average covers only 60 time units. Its two halves give 24.6 and 25.1. The quick mesh, with a quarter of the cells, is within 2% of the full one, so the mesh is probably not the main reason. We don't know for sure where the gap comes from.

Your plumes won't look exactly like ours at each moment. This flow is chaotic, so tiny differences between computers grow. Compare the averages, not single pictures. The full histories of both runs are in `reference/`.

## See the flow

From this folder:

```sh
paraview --script=scripts/open_result.py                  # your newest run, then press Play
RUN=quick paraview --script=scripts/open_result.py        # the quick run
```

To do it yourself, open `runs/full/plumes.foam` in ParaView, set **Case Type** to **Decomposed Case**, click **Apply**, color by `T`, set the color range from 0 to 1, and press Play.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `system/blockMeshDict` | The box and the mesh, thinner at both plates | Geometry and meshing |
| `0.orig/` | Boundary conditions | Boundary Conditions |
| `system/setExprFieldsDict` | The tiny random disturbance in the starting temperature | Patch after Initialization |
| `constant/g` | Gravity | Operating Conditions |
| `constant/transportProperties` | Viscosity, expansion and Prandtl number | Materials, density: boussinesq |
| `constant/turbulenceProperties` | No turbulence model | Viscous Model: Laminar |
| `system/fvSchemes`, `system/fvSolution` | Accuracy and solver settings | Solution Methods and Controls |
| `system/controlDict` | Time step, saving, heat at the plates | Run Calculation, Report Definitions |
| `reference/` | Our heat transfer histories | |

All values are without units: the box is 1 high, the temperature difference is 1, gravity is 1 and expansion is 1. Then the Rayleigh number is Pr / nu², which gives 100 million for `nu 1e-4` and `Pr 1`.

The full fields are saved every 10 time units, and the temperature alone every 0.1. That keeps the animation smooth without filling your disk.

## Try this

Make the Rayleigh number ten times smaller: in `constant/transportProperties`, change `nu` from `1e-4` to `3.162e-4`. Before you run it, predict: does the Nusselt number become ten times smaller too?

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **No plumes appear:** the start has no disturbance. Check that `setExprFields` ran.
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `runs/full/log.solver`.
