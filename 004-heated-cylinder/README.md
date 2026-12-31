# Heated cylinder in OpenFOAM: heat transfer in 2D

![Heat rolls up into swirls behind the hot cylinder](images/temperature.png)

Cool air flows past a hot cylinder at a Reynolds number of 100. The heat leaves in swirls, one from the top, then one from the bottom. We measure how well the air cools the cylinder (the Nusselt number) and how often the swirls leave (the Strouhal number). This is the case from [the video](https://youtu.be/NvCP6AV4PB0).

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **[ParaView](https://www.paraview.org/download/)**, to see the flow.
- **Python 3**, to print the results. No extra packages. The simulation also runs without it.
- A computer with at least **two cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 49,050 | 196,200 |
| Solver time | about 13 minutes on 4 cores | about 56 minutes on 12 cores of a Mac mini M6 |
| Disk space | about 370 MB | about 1 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
CORES=12 ./Allrun      # the command in the video: 12 cores
./Allrun               # the same mesh on 4 cores
./Allrun quick         # coarser mesh, 4 cores
```

Use the number of cores that your computer has. If you see "Permission denied", type `sh Allrun` instead. `./Allclean` deletes the run, so that you can start again.

### Or type each step yourself

```sh
blockMesh                                                # build the mesh
checkMesh                                                # test it
cp -R 0.orig 0                                           # starting fields
setFields                                                # small sideways push behind the cylinder
decomposePar                                             # split it into four parts
mpirun -np 4 buoyantBoussinesqPimpleFoam -parallel       # solve
touch heated-cylinder.foam                               # the empty file that ParaView opens
```

For another number of cores, change `numberOfSubdomains` in `system/decomposeParDict` and the number after `-np`.

## What you should get

`python3 scripts/results.py` prints these numbers for your run, averaged over the last 6 complete cycles:

| | Our run | Published formula |
|---|---|---|
| Nusselt number (heat loss) | 5.17 | 5.18, Churchill and Bernstein |
| Strouhal number (how often swirls leave) | 0.167 | 0.167, Roshko |
| Drag coefficient | 1.361 | |
| Lift coefficient | -0.340 to 0.340 | |

The quick mesh gave the same Nusselt number, 5.17, and a Strouhal number of 0.166.

**How far to trust it:** the heat formula is only accurate to about 20%, so part of that close match is luck. This is also a 2D, laminar case. At higher Reynolds numbers, the real flow becomes three-dimensional.

The heat loss is not the same all around the surface. The local Nusselt number is about 9.4 at the front, 4.8 at the top and 1.7 near the back. The front half loses about 75% of the heat. The full data is in `reference/`.

## See the temperature

From this folder:

```sh
paraview --script=scripts/open_result.py        # then press Play
```

To do it yourself, open `heated-cylinder.foam` in ParaView, set **Case Type** to **Decomposed Case**, click **Apply**, and color by `T` from 0 to 1. Temperature is saved every 0.1 time units from time 60 to 120.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `system/blockMeshDict` | Cylinder shape and mesh | Geometry and meshing |
| `0.orig/U`, `0.orig/p_rgh` | Flow boundary conditions | Boundary Conditions |
| `0.orig/T` | Temperature: cool air 0, hot surface 1 | Boundary Conditions, Thermal tab |
| `constant/transportProperties` | Viscosity and Prandtl number | Materials |
| `constant/turbulenceProperties` | Laminar flow | Viscous Model |
| `constant/g` | Gravity, set to zero | Operating Conditions |
| `system/setFieldsDict` | The small sideways push at the start | Patch, after Initialization |
| `system/fvSchemes`, `system/fvSolution` | Numerical schemes and solver settings | Solution Methods and Controls |
| `system/controlDict` | Time step, saving, heat loss, lift and drag | Run Calculation, Report Definitions |
| `reference/` | Our heat loss and lift over time, and the heat loss around the cylinder | |

Gravity is zero, so hot air doesn't rise here and the wind does all the work. That is called forced convection.

## Try this

Double the Reynolds number to 200: in `constant/transportProperties`, change `nu` from `0.01` to `0.005`, then run it again. Before you run it, predict: does the Nusselt number double too?

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below, run `./Allclean`, and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `log.buoyantBoussinesqPimpleFoam`.
