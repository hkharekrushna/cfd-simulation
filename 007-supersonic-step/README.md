# Supersonic step in OpenFOAM: Mach 3 air and shock waves, in 2D

![Shock waves in front of and above a step in a wind tunnel, colored by density](images/shocks.png)

Air rushes through a wind tunnel at Mach 3, three times the speed of sound. At time zero it meets a step on the floor. A curved shock wave jumps out in front of the step, hits the roof and bounces between the walls. This is the case from [the video](https://youtu.be/637GUdLhbhw). It uses the solver `rhoCentralFoam`.

It is a famous test case. Woodward and Colella (1984, *Journal of Computational Physics*, volume 54, pages 115 to 173) used it to compare numerical methods for strong shocks. [OpenFOAM's own tutorial](https://www.openfoam.com/documentation/tutorial-guide/3-compressible-flow/3.2-supersonic-flow-over-a-forward-facing-step) has the same step with 5,250 cells and another solver. Ours is much finer.

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **[ParaView](https://www.paraview.org/download/)**, to see the shocks.
- **Python 3**, only to print the check at the end. No extra packages.
- A computer with at least **four cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 64,512 | 1,032,192 |
| Cell size (the tunnel is 1 high) | 1/160 | 1/640 |
| Solver time | about 3 minutes on 4 cores of a cloud computer | 1 hour 40 minutes on 8 cores of a Mac mini M6 |
| Disk space | about 0.3 GB | about 4 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
CORES=8 ./Allrun            # the command in the video: 8 cores
./Allrun                    # the same on 4 cores
./Allrun quick              # cells four times wider, 4 cores
END=1 ./Allrun quick        # stop at time 1 instead of 4
MACH=2 ./Allrun quick       # another speed, in runs/quick-mach2
```

If you see "Permission denied", type `sh Allrun` instead. The results go into `runs/full` or `runs/quick`. `./Allclean` deletes all your runs.

### Or type each step yourself

```sh
mkdir -p runs/full && cp -R system constant runs/full/ && cp -R 0.orig runs/full/0
cd runs/full
blockMesh                                     # build the mesh
checkMesh                                     # test it
postProcess -func writeCellCentres -time 0     # only needed for scripts/summary.py
decomposePar                                  # split it between the cores
mpirun -np 4 rhoCentralFoam -parallel         # solve
touch step.foam                               # the empty file that ParaView opens
```

The number after `-np` must match `numberOfSubdomains` in `system/decomposeParDict`.

## The units

The numbers are scaled. The incoming pressure is 1, the temperature is 1 and the speed of sound is 1, so a speed of 3 is Mach 3. The incoming density is then 1.4. Time is scaled too: in a real tunnel 1 m high, with air at 20 °C, the whole run would last about 12 milliseconds.

## What you should get

At the end, `./Allrun` compares your run with exact theory. You can also call it with `python3 scripts/summary.py runs/full`.

| At Mach 3 | Theory | Run from the video | Quick run |
|---|---|---|---|
| Pressure at the foot of the step | 12.06 | 12.05 | 12.05 |
| Temperature at the foot of the step | 2.80 | 2.81 | 2.81 |
| Density jump across the front shock | 3.86 | 3.88 | 3.94 |

The front shock stands about 0.29 in front of the step.

**This checks the front shock only.** For the reflected shocks we looked at the pattern, but did not measure it against the published pictures. The faint ripples near the outlet come from the numerics. The air has no viscosity here, so there are no boundary layers. In a real tunnel, slow air near the walls would change the picture there.

## See the shocks

From this folder:

```sh
paraview --script=scripts/open_result.py                  # your newest run, then press Play
RUN=quick paraview --script=scripts/open_result.py        # the quick run
```

To do it yourself, open `runs/full/step.foam` in ParaView, set **Case Type** to **Decomposed Case**, click **Apply**, color by `rho`, and press Play.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `system/blockMeshDict` | The tunnel, the step and the mesh | Geometry and meshing |
| `0.orig/` | Boundary conditions and the speed | Boundary Conditions |
| `constant/thermophysicalProperties` | Ideal gas, scaled so that the speed of sound is 1 | Materials: ideal gas |
| `constant/turbulenceProperties` | No turbulence model | Viscous Model: Inviscid |
| `system/fvSchemes` | Kurganov flux and van Leer limiter | Solution Methods |
| `system/fvSolution` | Solver settings | Solution Controls |
| `system/controlDict` | Time step limit and saving | Run Calculation |

All fields are saved every 0.5, and the density alone every 0.01. That keeps the animation smooth without filling your disk.

## Try this

Slow the air down to Mach 2. In `0.orig/U`, change `speed 3;` to `speed 2;`, or type `MACH=2 ./Allrun quick`. Before you run it, predict: does the front shock move closer to the step, or farther away?

Stop at time 4 or earlier. At Mach 2 the front shock is still moving then, so the theory numbers don't match as closely as at Mach 3.

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **The run stops with a negative temperature:** lower `maxCo` in `system/controlDict`. We use 0.2.
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `runs/full/log.solver`.
