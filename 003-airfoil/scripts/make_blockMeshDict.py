#!/usr/bin/env python3
"""Writes system/blockMeshDict: a C-shaped 2D mesh around a NACA 0012 (chord = 1).
   python3 scripts/make_blockMeshDict.py          fine mesh (the one in the video)
   python3 scripts/make_blockMeshDict.py quick    coarser mesh, for a fast try"""
import math, os, sys
C = 2.0 if "quick" in sys.argv else 1.0   # cell size multiplier
R     = 200.0          # distance to the outer boundary, in chords
FIRST = 4e-6 * C       # height of the first cell on the wall
CORE  = 0.012 * C      # cell size in the region where stalled flow lives
GROW  = 1.10 ** C      # growth of the thin wall cells

def half(x):           # half thickness, sharp trailing edge (NASA's corrected formula)
    return 0.594689181*(0.298222773*math.sqrt(x) - 0.127125232*x - 0.357907906*x**2
                        + 0.291984971*x**3 - 0.105174606*x**4)
def normal(x):         # direction of the surface normal, degrees from downstream
    h = 1e-7; s = (half(x+h) - half(x-h))/(2*h)
    return 90 + math.degrees(math.atan(s))
def x_at(angle):
    a, b = 1e-6, 0.3
    for _ in range(80):
        m = math.sqrt(a*b); a, b = (m, b) if normal(m) > angle else (a, m)
    return a
def geo(length, a, b): # cells and total expansion for sizes running from a to b
    if abs(a/b - 1) < 1e-6: return max(1, round(length/a)), 1.0
    r = (length - a)/(length - b)
    return max(2, round(1 + math.log(b/a)/math.log(r))), b/a

def fan(length, n, first):                    # expansion that starts at size "first" and fills length with n cells
    lo, hi = 1.0000001, 2.0
    for _ in range(100):
        m = (lo+hi)/2; lo, hi = (m, hi) if first*(m**n-1)/(m-1) < length else (lo, m)
    return f"{lo**(n-1):.8g}"

# Corner points along the upper surface: x, direction of the line to the outer edge, cell size
corners = [(0.0, 180, 4e-4), (x_at(150), 150, 5e-4), (x_at(125), 125, 7e-4),
           (x_at(105), 105, 2e-3), (0.3, 90, 6e-3), (1.0, 82, 6e-4)]
def dist(x0, x1, n=400):
    pts = [(x0 + (x1-x0)*(i/n)**2 if x0 == 0 else x0 + (x1-x0)*i/n) for i in range(n+1)]
    pts = [(x, max(half(x), 0.0) if x < 1 else 0.0) for x in pts]
    return pts, sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))

# Away from the wall: thin cells, then even cells, then growth to the outer boundary
def sections(parts):
    L = sum(p[0] for p in parts); N = sum(p[1] for p in parts)
    return N, "( " + " ".join(f"({p[0]/L:.10g} {p[1]/N:.10g} {p[2]:.8g})" for p in parts) + " )"
def grow_len(a, b, g): return (b*g - a)/(g - 1)
def outward(first, core, g1, corelen, total, g2, even=False):   # even: no thin cells (wake exit)
    n1 = round(math.log(core/first)/math.log(g1)) + 1
    l1 = first*((core/first) ** (n1/(n1-1)) - 1)/((core/first) ** (1/(n1-1)) - 1)
    if even: l1 = n1*core
    n2 = round((corelen)/core); l2 = n2*core; l3 = total - l1 - l2
    n3 = round(math.log(1 + l3*(g2-1)/core)/math.log(g2))
    lo, hi = 1.0001, 2.0
    for _ in range(100):
        m = (lo+hi)/2; lo, hi = (m, hi) if core*(m**n3-1)/(m-1) < l3 else (lo, m)
    return sections([(l1, n1, 1 if even else core/first), (l2, n2, 1), (l3, n3, lo**(n3-1))])
NN, NG = outward(FIRST, CORE, GROW, 1.0, R, 1.15 ** C)
_,  XG = outward(FIRST, CORE, GROW, 1.0, R, 1.15 ** C, even=True)     # same cell count, thicker cells
NW, WG = outward(6e-4*C, 0.015*C, 1.06 ** C, 3.0, R-1, 1.10 ** C)

V, E, B, far, wall, sides = [], [], [], [], [], []
def v(x, y):
    V.append((x, y)); return len(V) - 1       # the copy at z = 1 gets number + NV
S = {}
for side in (1, -1):
    for i, (x, ang, _) in enumerate(corners):
        if side == -1 and i == 0: S[-1, 0] = S[1, 0]; continue
        t = math.radians(ang)
        inner = S[1, 5][0] if (side == -1 and i == 5) else v(x, side*half(x) if x < 1 else 0)
        S[side, i] = (inner, v(R*math.cos(t), side*R*math.sin(t)))
wake = v(R, 0); top = {s: v(R, s*R) for s in (1, -1)}
NV = len(V); up = lambda n: n + NV

def block(a, b, c, d, n, gx_in, gx_out, nb=None):      # a-b on the inside, d-c on the outside
    nb = nb or NG
    B.append(f"    hex ({a} {b} {c} {d} {up(a)} {up(b)} {up(c)} {up(d)}) ({n} {NN} 1)\n"
             f"    edgeGrading ({gx_in} {gx_out} {gx_out} {gx_in} {NG} {nb} {nb} {NG} 1 1 1 1)")
def curve(kind, a, b, pts):
    for z, o in ((0, 0), (1, NV)):
        p = " ".join(f"({x:.10g} {y:.10g} {z})" for x, y in pts)
        E.append(f"    {kind} {a+o} {b+o} " + (p if kind == "arc" else f"({p})"))
face = lambda a, b: f"({a} {b} {up(b)} {up(a)})"
total = 0
for s in (1, -1):
    for i in range(5):
        (x0, a0, s0), (x1, a1, s1) = corners[i], corners[i+1]
        pts, L = dist(x0, x1); n, g = geo(L, s0*C, s1*C)
        (p0, q0), (p1, q1) = S[s, i], S[s, i+1]
        curve("polyLine", p0, p1, [(x, s*y) for x, y in pts[1:-1]])
        m = math.radians((a0+a1)/2); curve("arc", q0, q1, [(R*math.cos(m), s*R*math.sin(m))])
        out = 1 if i < 4 else 1/float(fan(R*math.radians(a0-a1), n, 0.1))   # finer towards the wake
        if s == 1: block(p0, p1, q1, q0, n, f"{g:.8g}", f"{out:.8g}")
        else:      block(p1, p0, q0, q1, n, f"{1/g:.8g}", f"{1/out:.8g}")
        wall.append(face(p0, p1)); far.append(face(q0, q1)); total += n*NN
    p, q = S[s, 5]; WO = fan(R - V[q][0], NW, 0.05)
    if s == 1: block(p, wake, top[s], q, NW, WG, WO, XG)
    else:                                     # mirrored: same grading, blocks turned over
        a, b, c, d = p, wake, top[s], q
        B.append(f"    hex ({up(a)} {up(b)} {up(c)} {up(d)} {a} {b} {c} {d}) ({NW} {NN} 1)\n"
                 f"    edgeGrading ({WG} {WO} {WO} {WG} {NG} {XG} {XG} {NG} 1 1 1 1)")
    far += [face(q, top[s]), face(wake, top[s])]; total += NW*NN

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "system", "blockMeshDict")
with open(here, "w") as f:
    f.write("// Written by scripts/make_blockMeshDict.py. Change the numbers there.\n"
            "FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }\n\n"
            "scale 1;   // chord = 1\n\nvertices\n(\n")
    for z in (0, 1): f.writelines(f"    ({x:.10g} {y:.10g} {z})\n" for x, y in V)
    f.write(");\n\nblocks\n(\n" + "\n".join(B) + "\n);\n\nedges\n(\n" + "\n".join(E) + "\n);\n\n")
    f.write("defaultPatch { name frontAndBack; type empty; }\n\nboundary\n(\n")
    for name, typ, fs in (("airfoil", "wall", wall), ("farfield", "patch", far)):
        f.write(f"    {name}\n    {{\n        type {typ};\n        faces ( " + " ".join(fs) + " );\n    }\n")
    f.write(");\n")
print(f"{total} cells: {2*sum(geo(dist(corners[i][0],corners[i+1][0])[1],corners[i][2]*C,corners[i+1][2]*C)[0] for i in range(5))}"
      f" around the airfoil, {NW} along the wake, {NN} outward")
