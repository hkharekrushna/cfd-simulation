"""Prints the main numbers of a run, finished or not.   python3 scripts/summary.py runs/full"""
import glob, re, sys

run = sys.argv[1] if len(sys.argv) > 1 else "runs/full"
k, rho, Cp, L, W, start = 0.14, 885, 2390, 187210, 0.05, 298.15    # the same values as in constant/


def table(pattern):
    rows = []
    for f in sorted(glob.glob(f"{run}/postProcessing/{pattern}"), key=lambda f: float(f.split("/")[-2])):
        new = [[float(v) for v in re.sub(r"[()]", " ", l).split()] for l in open(f) if l.strip() and l[0] != "#"]
        rows = [r for r in rows if new and r[0] < new[0][0]] + new
    return rows


melted, wall = table("melted/*/volFieldValue.dat"), table("wallHeat/*/surfaceFieldValue.dat")
if not melted or not wall: sys.exit(f"No results found in {run}. Run ./Allrun first.")
n = min(len(melted), len(wall)); melted, wall = melted[:n], wall[:n]
t = [r[0] for r in melted]; m = [r[1] for r in melted]; flux = [-k * r[1] for r in wall]


def when(level):
    i = next((i for i, v in enumerate(m) if v >= level), None)
    return "not reached" if i is None else f"{(t[i] if i == 0 else t[i-1] + (level - m[i-1]) / (m[i] - m[i-1]) * (t[i] - t[i-1])) / 60:.1f} min"


print(f"Run up to {t[-1] / 60:.1f} minutes          this run      run from the video (hot wall 70 C)")
for level, ref in ((0.25, 32.5), (0.5, 65.5), (0.75, 105.9), (0.9, 141.6)):
    print(f"  {100 * level:.0f} % melted after          {when(level):>12s}      {ref} min")
print(f"  melted at the end          {100 * m[-1]:10.1f} %      98.7 % at 180 min")
heat = sum((flux[i] + flux[i-1]) / 2 * (t[i] - t[i-1]) for i in range(1, n))
stored = rho * W * (Cp * (melted[-1][2] - melted[0][2]) + L * (m[-1] - m[0]))
print(f"  heat in against heat stored: {100 * (heat - stored) / stored:+.2f} % difference")
