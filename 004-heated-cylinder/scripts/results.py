#!/usr/bin/env python3
"""Heat loss, swirl rate, drag and lift of your run, averaged over the last 6 complete cycles.   python3 scripts/results.py"""
import glob, os, re, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

def table(name):
    rows = {}
    for f in glob.glob(f"postProcessing/{name}/*/*.dat"):
        for line in open(f):
            if line.strip() and not line.startswith("#"):
                v = [float(x) for x in line.split()]; rows[v[0]] = v
    return [rows[t] for t in sorted(rows)]

def average(rows, column, a, b):
    """Average over time from a to b, for uneven time steps."""
    pick = [r for r in rows if a <= r[0] <= b]
    area = sum((q[0] - p[0]) * (p[column] + q[column]) / 2 for p, q in zip(pick, pick[1:]))
    return area / (pick[-1][0] - pick[0][0])

force, heat = table("forceCoeffs"), table("wallHeat_cylinder")
if not force or not heat: sys.exit("No results found. Run ./Allrun first.")
CD, CL = 1, 4                                       # columns in the force file
# A cycle starts each time the lift goes from minus to plus
start = [p[0] - p[CL] * (q[0] - p[0]) / (q[CL] - p[CL]) for p, q in zip(force, force[1:]) if p[CL] < 0 <= q[CL]]
if len(start) < 7: sys.exit(f"Only {max(len(start) - 1, 0)} complete cycles so far. Let the run go on longer.")
a, b = start[-7], start[-1]
lift = [r[CL] for r in force if a <= r[0] <= b]
nu = float(re.search(r"^\s*nu\s+([\d.eE+-]+)", open("constant/transportProperties").read(), re.M).group(1))
Re, Pr = 1 / nu, 0.71                               # speed 1, diameter 1
formula = 0.3 + 0.62 * Re**.5 * Pr**(1/3) / (1 + (0.4 / Pr)**(2/3))**.25 * (1 + (Re / 282000)**.625)**.8

print(f"Reynolds number {Re:.0f}, averaged over 6 cycles, time {a:.1f} to {b:.1f}")
print(f"  Nusselt number     {average(heat, 1, a, b):.2f}      Churchill and Bernstein formula: {formula:.2f}")
print(f"  Strouhal number    {6 / (b - a):.3f}     " + (f"Roshko formula: {0.212 * (1 - 21.2 / Re):.3f}" if 50 <= Re <= 150 else "(Roshko's formula is for Reynolds numbers 50 to 150)"))
print(f"  Drag coefficient   {average(force, CD, a, b):.3f}")
print(f"  Lift coefficient   {min(lift):.3f} to {max(lift):.3f}")
