# Airfoil lift and stall in OpenFOAM, in 2D

![Vortices breaking away from the stalled airfoil at 25 degrees](images/stall.png)

Air flows over a NACA 0012 wing section at a Reynolds number of 6 million. We tilt it step by step from 0 to 20 degrees, until it stalls and loses lift. This is the case from [the video](https://youtu.be/8OzpanRGaxs).

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **Python 3**, which writes the airfoil shape and prints the results. No extra packages.
- **[ParaView](https://www.paraview.org/download/)**, to see the flow.
- A computer with at least **four cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 88,592 | 350,336 |
| Solver time for one angle | about 8 minutes on 4 cores | about 12 minutes on 10 cores of a Mac mini M6 |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
START=600 END=8000 CORES=10 ./Allrun 10    # the command in the video: 10 degrees, 10 cores
./Allrun 10                                # the same on 4 cores
./Allrun 10 quick                          # coarser mesh, 4 cores
CAP=1 ./Allrun 0                           # for an angle that crashes at the start, see below
```

The number after `./Allrun` is the angle. `START` is the number of first-order steps, and `END` is the last step. Each angle gets its own folder, such as `runs/10`. Run one angle at a time. If you see "Permission denied", type `sh Allrun 10` instead.

`python3 scripts/summary.py` prints lift and drag for every angle you have finished. `./Allclean` deletes all your runs.

**Use `CAP=1` for 0, 5, 20 and 25 degrees.** On our mesh these angles crashed in the first steps. `CAP=1` limits the speed to 5 times the wind speed, which gets them past the start. The fastest air in the final flow is well below that limit, so it doesn't change the answer.

### Or type each step yourself

```sh
mkdir -p runs/10 && cp -R system constant scripts runs/10/ && cp -R 0.orig runs/10/0
cd runs/10
sh scripts/set_angle.sh 10                      # turn the wind to 10 degrees
python3 scripts/make_blockMeshDict.py           # airfoil shape and mesh file
blockMesh                                       # build the mesh
checkMesh                                       # test it
decomposePar                                    # split it into four parts
```

Now keep the accurate schemes for later, and start with first order:

```sh
cp system/fvSchemes system/fvSchemes.accurate
cp system/fvSchemes.start system/fvSchemes
```

In `system/controlDict`, set `endTime 600;` and `writeInterval 600;`. Then:

```sh
mpirun -np 4 simpleFoam -parallel               # first order
cp system/fvSchemes.accurate system/fvSchemes
```

Set `endTime 8000;` and `writeInterval 1000;`. Then:

```sh
mpirun -np 4 simpleFoam -parallel               # second order, this gives the answer
reconstructPar -latestTime                      # join the parts
touch airfoil.foam                              # the empty file that ParaView opens
```

For another number of cores, change `numberOfSubdomains` in `system/decomposeParDict` and the number after `-np`.

`checkMesh` reports "Failed 1 mesh checks" because the cells at the wall are up to 1,490 times longer than they are tall. That is normal along a wall, where the flow changes quickly in one direction only.

## What you should get

Averages over the last 1,000 steps on the mesh from the video:

| Angle | Lift coefficient | Drag coefficient |
|---|---|---|
| 0° | 0.000 | 0.0078 |
| 5° | 0.545 | 0.0087 |
| 10° | 1.065 | 0.0120 |
| 15° | 1.497 | 0.0207 |
| 16° | 1.557 | 0.0241 |
| 17° | 1.600 | 0.0289 |
| 18° | 1.615 | 0.0361 |
| 19° | 1.579 | 0.0489 |
| 20° | about 1.41 | about 0.078 |

The quick mesh gave 1.067 and 0.0114 at 10°. At 20° the values were still drifting slowly when the run ended. The full histories are in `reference/`.

**Compared with NASA's wind tunnel** ([Ladson, 1988](https://tmbwg.github.io/turbmodels/NACA0012_validation/CLCD_Ladson_expdata.dat), Reynolds number 6 million): our lift is within 1% from 10° to 17°, and our drag is good at 10° but about 16% too high at 15°. Stall is different. In the tunnel, lift collapses suddenly near 18°, while ours falls slowly. Real stall is three-dimensional, so trust this setup before stall and be careful after it.

## See the flow

From this folder:

```sh
paraview --script=scripts/open_result.py                             # your newest run, speed
ANGLE=18 SHOW=pressure paraview --script=scripts/open_result.py      # 18 degrees, pressure
```

Every angle uses the same color scale, so you can compare them. The picture stays flat because the wind turns, not the wing.

To do it yourself, open `runs/10/airfoil.foam` in ParaView, click **Apply**, go to the last time, and color by `U` or `p`. The wind speed is 1, so the pressure coefficient is 2 × `p`.

## The moving vortices at 25 degrees

This run follows time, with pimpleFoam. It starts from the steady run at 25 degrees:

```sh
CORES=10 CAP=1 ./Allrun 25
CORES=10 ./Allrun.moving
ANGLE=25-moving paraview --script=scripts/open_result.py             # then press Play
```

It is much slower: about 2 hours on 10 cores of a Mac mini M6. It also saves about 300 pictures of the flow, which need about 4 GB.

The run stops at time 7.5. We ran ours to 16, but after 7.5 the turbulence values became negative and the flow was no longer believable, so we don't use that part. If you want a longer run, try a smaller `deltaT` in `system.moving/controlDict`.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `scripts/make_blockMeshDict.py` | Airfoil shape and the C-shaped mesh | Geometry and meshing |
| `scripts/set_angle.sh` | Wind direction | Velocity Inlet, x and y components |
| `0.orig/` | Boundary conditions | Boundary Conditions |
| `constant/transportProperties` | Viscosity | Materials |
| `constant/turbulenceProperties` | k-omega SST | Viscous Model |
| `system/fvSchemes.start`, `system/fvSchemes` | First-order start, then second order | Solution Methods |
| `system/fvSolution` | Solver settings | Solution Methods and Controls |
| `system/controlDict` | Steps, saving, lift and drag, y+ | Run Calculation, Report Definitions |
| `system.moving/` | The same settings for the 25° run in time | Transient solver |
| `reference/` | Our lift and drag histories | |

## Try this

Run the angle -10: `./Allrun -10`. Before you run it, predict: what happens to the lift, and what happens to the drag?

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **The solver stops in the first steps with "floating point exception":** delete that angle's folder and try again with `CAP=1`.
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `runs/10/log.simpleFoam`.
