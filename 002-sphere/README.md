# Flow past a sphere in OpenFOAM, with a 3D mesh

![Hairpin vortices behind the sphere](images/hairpins.png)

Laminar flow past a sphere at Reynolds number 300. The wake rolls up into 3D loops, called hairpin vortices, which break away one after another. This is the case from [the video](https://youtu.be/T-PGTGWAYos).

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **Python 3**, for the drag and Strouhal numbers. No extra packages.
- **[ParaView](https://www.paraview.org/download/)**, to see the vortices.
- A computer with at least **four cores**.

This case is much bigger than the cylinder, so choose the size that fits your computer:

| | Quick run | Run from the video |
|---|---|---|
| Cells | 321,000 | 2,488,840 |
| Time step | 0.03 | 0.015 |
| Solver time on a Mac mini M6 | about 10 minutes on 6 cores | about 3 hours on 10 cores |
| Free disk space | about 1 GB | about 8 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
./Allrun quick      # coarse mesh, 4 cores, runs in the folder quick-run
./Allrun quick 6    # the same on 6 cores
./Allrun            # the mesh from the video, 10 cores
./Allrun 8          # the same on 8 cores
```

If you see "Permission denied", type `sh Allrun quick` instead. `./Allclean` deletes your runs, so that you can start again.

### Or type each step yourself

First, build the mesh on four cores:

```sh
blockMesh                                        # the box, made of simple cubes
decomposePar                                     # split it into four parts
mpirun -np 4 snappyHexMesh -parallel -overwrite  # build the 3D mesh around the sphere
reconstructParMesh -constant                     # join the parts again
checkMesh                                        # test it
```

Next, set the number of cores for the solver. In `system/decomposeParDict`, change these two lines:

```
numberOfSubdomains 10;
method scotch;
```

Then set the starting fields and run:

```sh
cp -R 0.orig 0                          # copy in the starting files
setFields                               # small upward push, so the shedding starts sooner
decomposePar -force                     # split the case again, now for 10 cores
mpirun -np 10 pimpleFoam -parallel      # solve
python3 scripts/forces.py 90            # drag, side force and Strouhal number
```

The number after `-np` must match `numberOfSubdomains`. Before you build the mesh again, change the two lines back to `4` and `hierarchical`.

## What you should get

Averaged from t = 90 to the end, over whole shedding cycles:

| | Quick run | Run from the video | Published simulations |
|---|---|---|---|
| Mean drag coefficient | 0.659 | 0.654 | 0.656 to 0.671 |
| Strouhal number | 0.130 | 0.132 | 0.134 to 0.140 |
| Mean side force coefficient | 0.070 | 0.066 | 0.065 to 0.070 |

The published values come from the tables in [this Fluent study](https://arxiv.org/pdf/2205.05999) and [this OpenFOAM study](https://arxiv.org/pdf/2309.08882). `forces.py` prints the side force as `Cl`. Small differences in the last digit are normal. To print our numbers from the full history, run `python3 scripts/forces.py 90 reference`.

After the start-up, the Courant number stays close to 1.

## See the vortices

Let the script set up the view, from this folder:

```sh
paraview --script=scripts/open_result.py
```

For the quick run, type `cd quick-run` first. Press Play to watch the vortices move. To make the wake easier to see, the script smooths the surface, hides it close to the sphere, and fades out the far end.

To draw the plain surface yourself:

1. Open `sphere.foam` in ParaView, set **Case Type** to **Decomposed Case**, and click **Apply**. Go to the last saved time.
2. Add the filter **Gradient**. Choose `U` as the scalar array, tick **Compute QCriterion** and **Compute Vorticity**, and click **Apply**.
3. Add the filter **Contour**. Contour by `Q Criterion` at the value `0.003`, and click **Apply**.
4. Color by `Vorticity`, X component, set the range from -1 to 1, and choose the preset **Cool to Warm**. The two legs of each hairpin turn blue and red.

This plain surface also wraps around the sphere itself, which is the part that the script hides.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `0.orig/U`, `0.orig/p` | Boundary conditions for velocity and pressure | Boundary Conditions |
| `constant/transportProperties` | Viscosity | Materials |
| `constant/turbulenceProperties` | Laminar flow | Viscous Model |
| `system/blockMeshDict` | The box, with cubes 0.4 wide | Geometry and meshing |
| `system/snappyHexMeshDict` | The sphere, the smaller cells and the wall layers | Fluent Meshing |
| `system/controlDict` | Time step, end time, saving, drag | Run Calculation, Report Definitions |
| `system/fvSchemes`, `system/fvSolution` | Numerical methods and solver settings | Solution Methods and Controls |
| `system/setFieldsDict` | The small upward push | Patch |
| `system/decomposeParDict` | The split between cores | Parallel settings |
| `reference/` | Our drag history and our mesh check | |

## Try this

Set `nu 0.004;` in `constant/transportProperties`, so that the Reynolds number becomes 250. Before you run it, predict: will the wake shed vortices, or stay steady? Run `./Allclean` first, because it deletes the old run. The quick run is enough to find out.

If the wake stays steady, `forces.py` can't find a shedding rhythm, and it may tell you so or print a Strouhal number that means nothing. Look at how large the swing is.

## Smoother animations

From t = 120, the case saves the flow every 0.6. For the animation in the video we saved it every 0.15. To do the same, set `writeInterval 10;` in the `animation` part of `system/controlDict`. That needs about 17 GB.

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **"There are not enough slots available":** you asked for more cores than your computer has. Give a smaller number, such as `./Allrun quick 4`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the lines below. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ./Allclean
  ./Allrun quick
  ```
- **Any other step fails:** read the end of its `log.` file, such as `log.snappyHexMesh`.
