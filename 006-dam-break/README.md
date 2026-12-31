# Dam break in OpenFOAM: water that splashes, in 2D

![A sheet of water flying over a block in a tank](images/splash.png)

A column of water stands on the left side of a tank. At time zero the wall that holds it disappears. The water runs along the floor, hits a small block, flies across the tank as a curved sheet and splashes everywhere. This is the case from [the video](https://youtu.be/1-uCW4DbSGE). It uses the volume of fluid method, with the solver `interFoam`.

The tank, the water column and the block have the same sizes as in [OpenFOAM's own dam break tutorial](https://www.openfoam.com/documentation/tutorial-guide/tutorialse8.php). That one has 2,268 cells. Ours is much finer.

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **[ParaView](https://www.paraview.org/download/)**, to see the water.
- **Python 3**, only to print the check at the end. No extra packages.
- A computer with at least **four cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 84,976 | 764,784 |
| Cell size | 2 mm | 0.67 mm |
| Solver time | 21 minutes for the first second, on 4 cores of a cloud computer | 8 hours 30 minutes on 10 cores of a Mac mini M6 |
| Disk space | about 0.6 GB | about 5 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
CORES=10 ./Allrun           # the command in the video: 10 cores
./Allrun                    # the same on 4 cores
./Allrun quick              # cells three times bigger, 4 cores
END=0.5 ./Allrun quick      # only the first half second
./Allrun check              # no block, to compare with the 1952 experiment
```

If you see "Permission denied", type `sh Allrun` instead. The results go into `runs/full`, `runs/quick` or `runs/check`. `./Allclean` deletes all your runs.

### Or type each step yourself

```sh
mkdir -p runs/full && cp -R system constant runs/full/ && cp -R 0.orig runs/full/0
cd runs/full
blockMesh                                     # build the mesh
checkMesh                                     # test it
setFields                                     # put the water column in place
decomposePar                                  # split it into four parts
mpirun -np 4 interFoam -parallel              # solve
touch water.foam                              # the empty file that ParaView opens
```

For another number of cores, change `numberOfSubdomains` in `system/decomposeParDict` and the number after `-np`.

## What you should get

| Time | What happens |
|---|---|
| 0.13 s | the water reaches the block |
| 0.34 s | the sheet hits the right wall |
| 0.6 s | about half of the water has crossed the block |
| just before 1 s | the water comes back and climbs the left wall |

`python3 scripts/summary.py runs/full` prints the first one. About 1% of the water leaves through the open top. The log shows this as `Phase-1 volume fraction`.

Your drops won't look exactly like ours. Small differences between computers grow in the splash. In the quick run, the cells are too big for most of the drops.

### Compared with an experiment

Martin and Moyce (1952, *Philosophical Transactions of the Royal Society A*, volume 244) measured how fast a real column of water runs along a floor without a block. `./Allrun check` removes the block and uses 1 mm cells.

| | Front speed, in units of √(2 g × column width) |
|---|---|
| Our run without the block | 1.24 |
| Experiment, 1952 | 1.29 |

**We are about 4% slower.** This checks the run along the floor. It does not check the splash: the case is 2D, so every drop is really a long thread of water, and real drops break up in three dimensions. Our front positions are in `reference/front_no_block.csv`.

## See the water

From this folder:

```sh
paraview --script=scripts/open_result.py                  # your newest run, then press Play
RUN=quick paraview --script=scripts/open_result.py        # the quick run
```

To do it yourself, open `runs/full/water.foam` in ParaView, set **Case Type** to **Decomposed Case**, click **Apply**, color by `alpha.water`, set the color range from 0 to 1, and press Play.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `system/blockMeshDict` | The tank, the hole for the block, and the mesh | Geometry and meshing |
| `system/blockMeshDict.check` | The same tank without the block | |
| `0.orig/` | Boundary conditions | Boundary Conditions |
| `system/setFieldsDict` | Where the water is at the start | Cell Registers, then Patch the volume fraction |
| `constant/g` | Gravity | Operating Conditions |
| `constant/transportProperties` | Water, air and surface tension | Materials, Multiphase phases |
| `constant/turbulenceProperties` | No turbulence model | Viscous Model: Laminar |
| `system/fvSchemes`, `system/fvSolution` | Accuracy and solver settings | Solution Methods and Controls |
| `system/controlDict` | Time step limits and saving | Run Calculation |

Velocity, pressure and water are saved every 0.1 s, and the water alone every 0.004 s. That keeps the animation smooth without filling your disk.

One honest note: we changed the time step limits while our own run was going, to save time. The files here hold the final settings (`maxCo 0.9`, `maxAlphaCo 0.5`) for the whole run, so your run time can differ from ours.

## Try this

Take the tank to the Moon: in `constant/g`, change `-9.81` to `-1.62`. Before you run it, predict: does the splash go higher, or does everything just get slower? Everything takes longer on the Moon, so give it more time, such as `END=5 ./Allrun quick`.

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **There is no water:** check that `setFields` ran, and look at the end of `log.setFields`.
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `runs/full/log.solver`.
