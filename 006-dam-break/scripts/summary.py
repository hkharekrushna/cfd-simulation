"""When the water reaches the block, or how fast it runs along the floor.   python3 scripts/summary.py runs/full"""
import array, glob, os, re, sys

run = sys.argv[1] if len(sys.argv) > 1 else "runs/full"
WIDTH, G = 0.146, 9.81                       # width of the water column, gravity
# Martin and Moyce (1952), Table 2: front position in column widths, and time in units of sqrt(width / 2g)
Z = [1.44, 1.67, 1.89, 2.11, 2.33, 2.56, 2.78, 3.00, 3.22, 3.44, 3.67, 3.89]
E = [1.19, 1.43, 1.63, 1.83, 1.98, 2.20, 2.32, 2.51, 2.65, 2.83, 2.97, 3.11]


def read(path):
    """The values in the cells, from a binary OpenFOAM field. None if they are all the same."""
    b = open(path, "rb").read()
    m = re.search(rb"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\(", b)
    if not m: return None
    a = array.array("d")
    a.frombytes(b[m.end():m.end() + 8 * int(m[1])])
    return a


def slope(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)


parts = []
for p in glob.glob(f"{run}/processor[0-9]*"):
    x, y = read(p + "/0/Cx"), read(p + "/0/Cy")
    low = sorted((i for i in range(len(x)) if y[i] < 0.1), key=lambda i: -x[i])      # near the floor, from the right
    if low: parts.append((p, x, low))
if not parts: sys.exit(f"No results found in {run}. Run ./Allrun first.")
times = sorted((d for d in os.listdir(parts[0][0]) if re.fullmatch(r"[\d.]+(e-?\d+)?", d)), key=float)
block = "(438" in open(run + "/system/blockMeshDict").read() or "(146 24" in open(run + "/system/blockMeshDict").read()
goal = 0.29 if block else 3.97 * WIDTH
t, front = [], []
for d in times:
    far = 0
    for p, x, low in parts:
        a = read(f"{p}/{d}/alpha.water")
        if a: far = max(far, next((x[i] for i in low if a[i] > 0.5), 0))
    t.append(float(d)); front.append(max(far, front[-1] if front else 0))
    if far >= goal: break


def when(place):
    """Time at which the front passes this place, between two saves."""
    for i in range(1, len(t)):
        if front[i] >= place: return t[i - 1] + (t[i] - t[i - 1]) * (place - front[i - 1]) / (front[i] - front[i - 1])


if block:
    print(f"The water reaches the block after {t[-1]:.3f} s" if front[-1] >= goal else "The water has not reached the block yet.")
elif front[-1] < Z[-1] * WIDTH: print("The run is too short to compare with the experiment.")
else:
    ours = slope([when(z * WIDTH) * (2 * G / WIDTH) ** 0.5 for z in Z], Z); theirs = slope(E, Z)
    print(f"Front speed along the floor, in units of sqrt(2 g width)\n  this run    {ours:.2f}   ({ours * (2 * G * WIDTH) ** 0.5:.2f} m/s)\n  experiment  {theirs:.2f}   Martin and Moyce, 1952\n  difference  {100 * (ours / theirs - 1):+.1f} %")
