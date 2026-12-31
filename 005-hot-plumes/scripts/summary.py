"""Average Nusselt number at the hot and cold plates.   python3 scripts/summary.py runs/full"""
import glob, os, sys

run = sys.argv[1] if len(sys.argv) > 1 else "runs/full"
START = 40                                   # leave out the beginning


def read(plate):
    rows = []
    for f in sorted(glob.glob(f"{run}/postProcessing/{plate}/*/surfaceFieldValue*.dat"), key=lambda f: float(f.split(os.sep)[-2])):
        for line in open(f):
            if line.strip() and line[0] != "#":
                v = [float(x) for x in line.replace("(", " ").replace(")", " ").split()]
                rows.append((v[0], -v[2]))   # time, minus the vertical temperature gradient
    return rows


def mean(rows):
    return sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(rows, rows[1:])) / (rows[-1][0] - rows[0][0])


hot, cold = read("hotPlate"), read("coldPlate")
if not hot or not cold: sys.exit(f"No results found in {run}. Run ./Allrun first.")
end = hot[-1][0]
first = START if end > START + 10 else end / 2
h, c = (mean([r for r in p if r[0] >= first]) for p in (hot, cold))
print(f"Nusselt number, averaged from time {first:.0f} to {end:.0f}")
print(f"  hot plate   {h:.2f}\n  cold plate  {c:.2f}\n  average     {(h + c) / 2:.2f}")
if first < START: print(f"The run is short, so this includes the start. Average from time {START} for a fair comparison.")
