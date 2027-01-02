# PCM melting in OpenFOAM: a wax-like material heated from the side, in 2D

![Two pictures of the same box after 72 minutes: liquid and solid on the left, temperature on the right](images/melting.png)

A closed box is full of a solid, wax-like material. The left wall jumps to 70 °C, and the material melts for three hours. The liquid rises along the hot wall, so the top melts much faster than the bottom. This is the case from [the video](https://youtu.be/iNDAxmIg9m4). It uses the solver `buoyantBoussinesqPimpleFoam` with the source `solidificationMeltingSource`.

A material that we melt and freeze on purpose to store heat is called a **phase change material (PCM)**. Ours is lauric acid, a fatty acid found in coconut oil that many heat storage studies use.

## What you need

- **OpenFOAM v2612** from openfoam.com. The [cylinder guide](../001-cylinder/README.md#what-you-need) has the links for Linux, Windows and Mac. OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.
- **[ParaView](https://www.paraview.org/download/)**, to see the melting.
- **Python 3**, only to print the check at the end. No extra packages.
- A computer with at least **four cores**.

| | Quick run | Run from the video |
|---|---|---|
| Cells | 6,000 | 96,000 |
| Cell size | 1 mm | 0.25 mm |
| Time step | 0.1 s | 0.025 s |
| Solver time | about 13 minutes on 2 cores of a Mac mini M6 | about 19 hours on 8 cores of a Mac mini M6 |
| Disk space | about 0.2 GB | about 2.5 GB |

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. On Windows, work in the Ubuntu window, as described in the [cylinder guide](../001-cylinder/README.md#on-windows). Go to this folder, then:

```sh
./Allrun quick              # start here: bigger cells, 4 cores
CORES=8 ./Allrun            # the command in the video: 8 cores
./Allrun                    # the same on 4 cores
END=30 ./Allrun quick       # stop after 30 minutes of melting instead of 180
HOT=60 ./Allrun quick       # another hot wall temperature in °C, in runs/quick-hot60
```

If you see "Permission denied", type `sh Allrun` instead. The results go into `runs/full` or `runs/quick`. `./Allclean` deletes all your runs.

### Or type each step yourself

```sh
mkdir -p runs/full && cp -R system constant runs/full/ && cp -R 0.orig runs/full/0
cd runs/full
blockMesh                                              # build the mesh
checkMesh                                              # test it
decomposePar                                           # split it between the cores
mpirun -np 8 buoyantBoussinesqPimpleFoam -parallel     # solve
touch melting.foam                                     # the empty file that ParaView opens
```

The number after `-np` must match `numberOfSubdomains` in `system/decomposeParDict`.

## The material

| Lauric acid | Value |
|---|---|
| Melting temperature | 45.85 °C (the real material melts from about 43.5 to 48.2 °C) |
| Latent heat | 187.21 kJ/kg |
| Heat capacity | 2.39 kJ/(kg K) |
| Conductivity | 0.14 W/(m K) |
| Density | 885 kg/m³ |
| Kinematic viscosity | 6.7 × 10⁻⁶ m²/s |
| Thermal expansion | 8 × 10⁻⁴ 1/K |

## What you should get

At the end, `./Allrun` prints your numbers next to the ones from the video. You can also call it with `python3 scripts/summary.py runs/full`.

| Hot wall at 70 °C | Quick run | Run from the video |
|---|---|---|
| 25 % melted after | 28.1 min | 32.5 min |
| 50 % melted after | 52.5 min | 65.5 min |
| 75 % melted after | 83.5 min | 105.9 min |
| 90 % melted after | 113.7 min | 141.6 min |
| Melted after 3 hours | 100 % | 98.7 % |

The quick run melts 14 to 21 % faster than the run from the video. Its cells are too big for the thin liquid layer, and its time steps are four times longer. So use it to try things out and to compare one quick run with another, not for exact numbers.

## Is it right?

- **The first minutes, against exact theory:** before the liquid starts to flow, the Neumann solution says 4.05 % has melted after 3 minutes. The run from the video gives 4.06 %.
- **The whole melting, against a published lab test** with the same material, box size and wall temperature: the curves have the same shape, but ours is 4 percentage points ahead on average and 6 at most. The lab values were read from graphs in later papers, so they are not exact either.

Our model is simpler than the real thing: one melting temperature instead of a range, the same heat capacity and conductivity for solid and liquid, no change in volume, perfect insulation, and only 2D.

The lab test: Kamkari, Shokouhmand and Bruno, "Experimental investigation of the effect of inclination angle on convection-driven melting of phase change material in a rectangular enclosure" (2014), *International Journal of Heat and Mass Transfer*, volume 72, pages 186 to 200. We read its melted percentage from [Mecieb and Laouedj (2024)](https://www.etasr.com/index.php/ETASR/article/view/8063), and checked it with [a second paper](https://www.icrepq.com/icrepq21/355-21-hariss.pdf) that shows an earlier test in the same box.

## See the melting

From this folder:

```sh
paraview --script=scripts/open_result.py                  # your newest run, then press Play
RUN=quick paraview --script=scripts/open_result.py        # the quick run
```

To do it yourself, open `runs/quick/melting.foam` in ParaView, set **Case Type** to **Decomposed Case**, click **Apply**, go to a time after 0, color by `melting:alpha1`, and press Play. Zero is solid and one is liquid.

## What's in the folder

| File | What it sets | Closest place in Fluent |
|---|---|---|
| `system/blockMeshDict` | The box and the mesh | Geometry and meshing |
| `0.orig/` | Wall and starting temperatures | Boundary Conditions, Initialization |
| `constant/transportProperties` | Viscosity, thermal expansion | Materials |
| `constant/fvOptions` | Melting: latent heat, melting temperature, drag | Solidification & Melting model, mushy zone constant |
| `constant/turbulenceProperties` | No turbulence model | Viscous Model: Laminar |
| `system/fvSolution` | Solver settings. The pressure solver matters most for speed | Solution Methods and Controls |
| `system/controlDict` | Time step, saving, measuring points | Run Calculation, Report Definitions |

**Keep `beta 0;` in `constant/fvOptions`.** The melting source can add its own buoyancy, but this solver already has it. With another value, buoyancy counts twice.

All fields are saved every 60 seconds of melting. The video used every 10 seconds, which takes about 14 GB: set `writeInterval 400;` in `system/controlDict`.

## Try this

Cool the hot wall from 70 °C to 60 °C. In `0.orig/T`, change `343.15` to `333.15`, or type `HOT=60 END=300 ./Allrun quick`. Before you run it, predict: how long will it take to melt half of the wax? Just a little longer, or about twice as long?

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **It takes too long:** use `./Allrun quick`, or stop earlier with `END=30`.
- **"There are not enough slots available":** you asked for more cores than your computer has. Use a smaller `CORES`.
- **`mpirun` hangs and its log file stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the line below and try again. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ```
- **Any other step fails:** read the end of its log file, such as `runs/quick/log.solver`.
