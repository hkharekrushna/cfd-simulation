#!/usr/bin/env python3
"""Table of all finished steady angles: averages over the last 1000 steps.   python3 scripts/summary.py"""
import glob, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs"))
def rows(pattern):
    r = []
    for f in sorted(glob.glob(pattern), key=lambda p: float(p.split("/")[-2])):
        r += [l.split() for l in open(f) if l.strip() and not l.startswith("#")]
    return r
print("angle  steps    Cd mean   Cd min    Cd max    Cl mean   Cl min    Cl max    y+ min    y+ max    y+ mean  note")
for a in sorted((d for d in os.listdir(".") if re.fullmatch(r"-?\d+(\.\d+)?", d)), key=float):
    c = rows(f"{a}/postProcessing/forceCoeffs/*/coefficient*.dat")
    if not c: continue
    end = float(c[-1][0]); c = [x for x in c if float(x[0]) > end - 1000]
    cd = [float(x[1]) for x in c]; cl = [float(x[4]) for x in c]
    y = [x for x in rows(f"{a}/postProcessing/yPlus/*/yPlus*.dat") if x[1] == "airfoil"]
    y = [float(v) for v in y[-1][2:5]] if y else [float("nan")]*3
    note = "speed cap used" if os.path.exists(f"{a}/constant/fvOptions") else ""
    print(f"{a:>5} {end:6.0f} " + " ".join(f"{v:9.5f}" for v in (sum(cd)/len(cd), min(cd), max(cd), sum(cl)/len(cl), min(cl), max(cl), *y)), note)
