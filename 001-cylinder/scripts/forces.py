"""Mean drag, lift amplitude and Strouhal number from OpenFOAM's forceCoeffs files.
Run in the case folder:
  python3 scripts/forces.py 60             your run, averaged from t = 60
  python3 scripts/forces.py 60 reference   the run from the video"""
import glob, os, sys, math
t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 100
case = sys.argv[2] if len(sys.argv) > 2 else '.'
files = glob.glob(os.path.join(case, 'postProcessing', 'forceCoeffs', '*', 'coefficient.dat'))
if not files: sys.exit('No force data found. Run this in the case folder, after the solver.')
d = {}
for f in sorted(files, key=lambda p: float(os.path.basename(os.path.dirname(p)))):
    rows = [l.split() for l in open(f) if l.strip() and l[0] != '#']
    s = float(rows[0][0]); d = {t: v for t, v in d.items() if t < s}   # a restart replaces the overlap
    d.update({float(r[0]): (float(r[1]), float(r[4])) for r in rows})
T = sorted(t for t in d if t >= t0)
if not T: sys.exit(f'The run has no data after t = {t0:g} yet.')
cl = [d[t][1] for t in T]; m = (max(cl) + min(cl)) / 2
z = [a + (m - x) * (b - a) / (y - x) for a, b, x, y in zip(T, T[1:], cl, cl[1:]) if x < m <= y]
if len(z) < 2: sys.exit(f'Fewer than two shedding cycles after t = {t0:g}. Let the run go further, or use an earlier start time.')
W = [t for t in T if z[0] <= t < z[-1]]; cd = [d[t][0] for t in W]; c = [d[t][1] for t in W]
print(f'window {z[0]:.2f}-{z[-1]:.2f}, {len(z)-1} whole cycles')
print(f'Cd mean {sum(cd)/len(cd):.4f}, swing +-{(max(cd)-min(cd))/2:.4f}')
print(f'Cl amplitude {(max(c)-min(c))/2:.4f}, mean {sum(c)/len(c):.5f}, rms {math.sqrt(sum(x*x for x in c)/len(c)):.4f}')
print(f'Strouhal {(len(z)-1)/(z[-1]-z[0]):.4f}')
