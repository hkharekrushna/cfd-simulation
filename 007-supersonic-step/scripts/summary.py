"""Compares a finished run with exact theory.   python3 scripts/summary.py runs/full"""
import array, glob, os, re, sys

run = sys.argv[1] if len(sys.argv) > 1 else "runs/full"
g = 1.4                                      # ratio of specific heats, for air


def read(path):
    """The values in the cells, from a binary OpenFOAM field."""
    b = open(path, "rb").read()
    m = re.search(rb"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\(", b)
    a = array.array("d")
    a.frombytes(b[m.end():m.end() + 8 * int(m[1])])
    return a


def probe(name):
    """Average at the foot of the step over the last quarter of the run."""
    rows = [l.split() for f in glob.glob(f"{run}/postProcessing/stepFace/*/{name}") for l in open(f) if l.strip() and l[0] != "#"]
    end = max(float(r[0]) for r in rows)
    v = [float(r[1]) for r in rows if float(r[0]) > 0.75 * end]
    return sum(v) / len(v), end


try: M = float(re.search(r"^speed\s+([\d.]+)", open(run + "/0/U").read(), re.M)[1]); (p, end), (T, _) = probe("p"), probe("T")
except (OSError, TypeError, ValueError): sys.exit(f"No results found in {run}. Run ./Allrun first.")

# the row of cells on the floor in front of the step, at the last saved time
parts = glob.glob(f"{run}/processor[0-9]*")
last = max((d for d in os.listdir(parts[0]) if re.fullmatch(r"[\d.]+", d) and os.path.exists(f"{parts[0]}/{d}/rho")), key=float)
row = []
for q in parts:
    x, y, r = read(q + "/0/Cx"), read(q + "/0/Cy"), read(f"{q}/{last}/rho")
    row += [(y[i], x[i], r[i]) for i in range(len(x)) if x[i] < 0.6 and y[i] < 0.01]
low = min(a[0] for a in row)
row = sorted((x, r / g) for y, x, r in row if y < low * 1.01)              # the incoming density is 1.4
i = max(range(len(row) - 1), key=lambda i: row[i + 1][1] - row[i][1])      # steepest rise: the shock
behind = row[min(i + 7, len(row) - 1)][1]

pitot = ((g + 1) / 2 * M * M) ** (g / (g - 1)) * ((g + 1) / (2 * g * M * M - (g - 1))) ** (1 / (g - 1))
jump = (g + 1) * M * M / ((g - 1) * M * M + 2)
hot = 1 + (g - 1) / 2 * M * M
print(f"Mach {M:g}, up to time {end:.3g}          this run    theory")
for name, a, b in (("pressure at the foot of the step", p, pitot), ("temperature at the foot of the step", T, hot), ("density jump across the front shock", behind, jump)):
    print(f"  {name:36s} {a:7.2f}   {b:7.2f}   ({100 * (a / b - 1):+.1f} %)")
print(f"  front shock on the floor: {0.6 - row[i][0]:.2f} in front of the step")
