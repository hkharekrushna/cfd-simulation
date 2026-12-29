# Flow past a cylinder in OpenFOAM

![Vorticity behind the cylinder](images/wake.png)

This is the case from [the video](https://youtu.be/c8A_68LOLtA): laminar flow past a cylinder at Reynolds number 100. The incoming flow is steady, but the wake swings from side to side.

## What you need

- **OpenFOAM v2612** from openfoam.com:
  - **Linux:** [packages for Ubuntu, Debian, Fedora and others](https://gitlab.com/openfoam/core/openfoam/-/wikis/precompiled)
  - **Windows:** use Ubuntu inside Windows, as described under [On Windows](#on-windows)
  - **Mac with Apple silicon:** [OpenFOAM.app](https://github.com/gerlero/openfoam-app), which is what we used
- **Python 3**, for the drag and lift numbers. No extra packages.
- **[ParaView](https://www.paraview.org/download/)**, to see the flow.
- About **15 GB of free disk space** for the four-core run, or half that on one core. To need much less, see [Save disk space](#save-disk-space).

OpenFOAM from openfoam.org (versions such as 12 and 13) is a different edition, and this case is not written for it.

## Run it

Start OpenFOAM in a terminal. The command is `openfoam2612` for the Linux packages and `openfoam` for the Mac app. Go to this folder, then:

```sh
./Allrun            # four cores
./Allrun serial     # or one core: slower, but simpler
```

If you see "Permission denied", type `sh Allrun` instead.

The four-core run takes about half an hour on a Mac mini M6. `./Allclean` deletes the run, so that you can start again.

### On Windows

The same `./Allrun` command works on Windows, but only in the Ubuntu window:

| Where you type `./Allrun` | Does it work? |
|---|---|
| Command Prompt or PowerShell | No |
| Ubuntu window, after starting OpenFOAM | Yes |

`Allrun` is written for Linux and Mac. WSL (Windows Subsystem for Linux) adds Linux inside Windows. You need Windows 11, or Windows 10 version 2004 or later.

1. Open **PowerShell** as administrator, run this command, then restart the computer. [Microsoft's guide](https://learn.microsoft.com/windows/wsl/install) has more help.

   ```powershell
   wsl --install
   ```

2. Open **Ubuntu** from the Start menu. The first time, it asks you to create a username and password. Then install OpenFOAM, using the commands from the [official Ubuntu instructions](https://gitlab.com/openfoam/core/openfoam/-/wikis/precompiled/debian):

   ```sh
   curl -s https://dl.openfoam.com/add-debian-repo.sh | sudo bash
   sudo apt-get update
   sudo apt-get install openfoam2612-default git
   ```

3. Download this case inside Ubuntu, start OpenFOAM, and run it:

   ```sh
   cd ~
   git clone https://github.com/hkharekrushna/cfd-simulation.git
   cd cfd-simulation/001-cylinder
   openfoam2612
   ./Allrun
   ```

4. To see the flow, type `explorer.exe .` in the Ubuntu window. The case folder opens in Windows, and you can open `cylinder.foam` from there in ParaView for Windows.

### Or type each step yourself

```sh
blockMesh                              # build the mesh
checkMesh -allGeometry -allTopology    # test it
cp -R 0.orig 0                         # copy in the starting files
setFields                              # small sideways push, so the swinging starts sooner
icoFoam                                # solve, on one core
python3 scripts/forces.py 60           # drag, lift and Strouhal number
```

For four cores, replace the `icoFoam` line with these:

```sh
decomposePar                           # split the case into four parts
mpirun -np 4 icoFoam -parallel         # solve
reconstructPar                         # join the parts again
```

## What you should get

Averaged from t = 60 to the end, over whole swings of the wake:

| | This case | Published |
|---|---|---|
| Mean drag coefficient | 1.361 | about 1.35 |
| Strouhal number | 0.167 | 0.164 to 0.167 |
| Lift coefficient, highest value | 0.341 | |

Small differences in the last digit are normal. To print our numbers from the full drag and lift history, run `python3 scripts/forces.py 60 reference`.

The Courant number jumps to about 1.1 on the very first step, then settles near 0.6.

## See the flow

Open `cylinder.foam` in ParaView, click **Apply**, and color by `vorticity` (Z component). Or let the script set up the view, from this folder:

```sh
paraview --script=scripts/open_result.py
```

## What's in the folder

| File | What it sets | In Fluent |
|---|---|---|
| `0.orig/U`, `0.orig/p` | Boundary conditions for velocity and pressure | Boundary Conditions |
| `constant/transportProperties` | Viscosity | Materials |
| `system/blockMeshDict` | Geometry and mesh, 87,200 cells | Geometry and meshing |
| `system/controlDict` | Time step, end time, saving, drag and lift | Run Calculation, Report Definitions |
| `system/fvSchemes`, `system/fvSolution` | Numerical methods and solver settings | Solution Methods and Controls |
| `system/setFieldsDict` | The sideways push | Patch |
| `system/decomposeParDict` | The four-core split | Parallel settings |
| `reference/` | Our drag and lift history, and our mesh check | |

## Try this

1. **Reynolds number 200:** set `nu 0.005;` in `constant/transportProperties`. Before you run it, predict whether the wake will swing faster or slower. Near 200, the real wake starts to become three-dimensional, which this case can't show.
2. **A quick, coarser run:** in `system/blockMeshDict`, set `nIn 30; nMid 40; nWake 100; nRad 40;`. In `system/controlDict`, set `deltaT 0.01;` and `writeInterval 20;`. This has a quarter of the cells and half the time steps. Compare the drag and Strouhal number with the fine mesh.

Run `./Allclean` before each new run. It deletes the old one.

## Save disk space

The case saves the flow 750 times, for smooth animations. Setting `writeInterval 200;` in `system/controlDict` saves it 150 times and needs about 3 GB. The drag and lift numbers stay the same.

## If something goes wrong

- **"OpenFOAM is not active in this terminal":** start it first, as described under [Run it](#run-it).
- **"There are not enough slots available":** your computer has fewer than four cores. Use `./Allrun serial`.
- **`mpirun` hangs and `log.icoFoam` stays empty:** we saw this on a Mac with an M6 chip. Stop it with Ctrl+C, then run the lines below. The `12` is that chip's number of cores, so use the number that `sysctl -n hw.ncpu` prints on your Mac. Set this only if you have the problem.

  ```sh
  export HWLOC_SYNTHETIC="core:12 pu:1"
  ./Allclean
  ./Allrun
  ```
- **Any other step fails:** read the end of its `log.` file, such as `log.blockMesh`.
