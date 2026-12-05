"""IH rat rod - frame, rear leaf-spring suspension, front transverse torsion bars with roller arms, split wishbones, panhard, and a center-mounted steering box.

Builds one FreeCAD document ("IH_frame", saved to models/IH frame.FCStd) in the
same world coordinates as the IH rat rod assembly:

    X = across the car (+X is the left side)      Y = rearward (front axle at ~-22, rear axle at ~2773)
    Z = up (ground plane is Z = -404.2)           all dimensions in mm

Run it inside FreeCAD (the IH rat rod assembly should be open so the axle
positions can be read from it; otherwise the fallbacks below are used):

    exec(open('/home/sfeldma/Work/IH rat rod/scripts/build_frame.py').read())

Change the numbers in the PARAMETERS section and re-run to regenerate.
"""
import math
import FreeCAD
import Part
from FreeCAD import Vector as V, Rotation, Placement

IN = 25.4
EX, EY, EZ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
OUT_PATH = '/home/sfeldma/Work/IH rat rod/models/IH frame.FCStd'

# --------------------------------------------------------------------------
# PARAMETERS
# --------------------------------------------------------------------------
# Rails: C4x5.4 (4" web, 1.584" flange, 0.184" web, 0.296" flange), open side INWARD
RAIL_D, RAIL_BF, RAIL_TW, RAIL_TF = 4 * IN, 1.584 * IN, 0.184 * IN, 0.296 * IN
# Crossmembers: C3x4.1, open side rearward
CM_D, CM_BF, CM_TW, CM_TF = 3 * IN, 1.410 * IN, 0.170 * IN, 0.273 * IN
TP = 0.25 * IN                      # thickness of gusset / mounting plates (1/4")

# Rail layout, early-'30s Ford in plan: narrowest at the front crossmember, widening in one
# gentle curve to the hip (where the kick-up starts) and tangent to the parallel rear rails.
# The curve stays inboard of the wishbones, so the torsion arms can still swing inside them.
X_C_FRONT = 230.0                   # narrow front: outer web near 250
SHOCK_TOP_X = 415.0                 # shock tower top |X| (where it was with the rails at 325)
X_C_REAR = 495.3                    # = rear axle spring-perch X (39.0" between perches); the hip width
Z_F = 0.0                           # front rail centreline; set below once the axle pad height is known
Z_R = 225.0                         # rail centerline height, rear (kicked-up) section
Y_RAIL_END = 3550.0
Y_KICK0, Y_KICK1 = 1750.0, 2150.0   # kick-up over the rear axle; Y_KICK0 is the hip
CM_YS = [70.0, 620.0, 900.0, 1350.0, 2400.0, None, 3450.0]   # 70 = front crossmember; None -> rear axle Y
Y_RAIL_FRONT = CM_YS[0] - CM_TW / 2.0   # rails end flush with the front face of the front crossmember

# Rivets: 3/8"
RIV_R, HOLE_R = 0.375 * IN / 2, 0.405 * IN / 2
HEAD_R, HEAD_R2, HEAD_H = 7.95, 5.5, 6.35
TAIL_R, TAIL_H = 6.35, 3.2

# Rear leaf springs (over the axle, 42" eye to eye, 5 leaves 2" x 1/4")
SPRING_W, LEAF_T = 2 * IN, 0.25 * IN
LEAF_HALF = [228.6, 304.8, 381.0, 457.2, 533.4]     # half lengths, short -> long
LEAF_RB = 4842.0                                    # arch radius of bottom leaf underside
PAD_TOP_Z = 50.8                                    # top of spring pad on the axle
AXLE_TUBE_HALF = 35.4

# Front torsion suspension
BAR_R = 0.5 * IN                    # 1" torsion bar
PERCH_X = 345.0                     # the axle's spring pad (centre-bolt indent), re-measured from the axle
SHOCK_AX_X, SHOCK_AX_Z = 596.5, -28.5   # the axle's original shock-mount holes (re-measured from the axle)
# --------------------------------------------------------------------------
# measured / fallback values from the assembly
# --------------------------------------------------------------------------
try:
    _asm = FreeCAD.getDocument('IH_rat_rod')
except Exception:
    _asm = None
try:
    Y_REAR_AXLE = _asm.getObject('Body003').Placement.Base.y
except Exception:
    Y_REAR_AXLE = 2773.317
try:
    _fa = _asm.getObject('Body').Shape
    _c = _fa.common(Part.makeBox(10, 400, 1000, V(-5, -200, -500)))
    FA_Y0, FA_Y1 = _c.BoundBox.YMin, _c.BoundBox.YMax
    Y_FA = (FA_Y0 + FA_Y1) / 2.0
except Exception:
    _fa = None
    Y_FA, FA_Y0, FA_Y1 = -22.2, -44.4, 0.0

def axle_top(x):
    """Z of the top of the front axle beam at |x| (live from the assembly)."""
    try:
        c = _fa.common(Part.makeBox(10, 400, 1000, V(abs(x) - 5, -200, -500)))
        return c.BoundBox.ZMax
    except Exception:
        return -169.5

def axle_mid(x):
    """Z of the middle of the front axle beam at |x| (live from the assembly)."""
    try:
        c = _fa.common(Part.makeBox(10, 400, 1000, V(abs(x) - 5, -200, -500)))
        return (c.BoundBox.ZMin + c.BoundBox.ZMax) / 2.0
    except Exception:
        return -175.0

try:                                    # find the spring-pad indent and the shock-mount hole on the real axle
    for _f in _fa.Faces:
        _sf, _b = _f.Surface, _f.BoundBox
        if _sf.__class__.__name__ != 'Cylinder' or _b.XMin < 0:
            continue
        if abs(_sf.Axis.z) > 0.99 and abs(_sf.Radius - 9.525) < 0.2:
            PERCH_X = (_b.XMin + _b.XMax) / 2.0
        elif abs(_sf.Axis.y) > 0.99 and abs(_sf.Radius - 9.5) < 0.2 and _f.Area > 2000:
            SHOCK_AX_X, SHOCK_AX_Z = (_b.XMin + _b.XMax) / 2.0, (_b.ZMin + _b.ZMax) / 2.0
except Exception:
    pass

ARM_CC = {'L': 16.5 * IN, 'R': 16.5 * IN}   # custom torsion arms, both 16.5 in: hub centre to tip hole
ARM_T = 0.75 * IN                   # arm thickness (forged aluminium I-beam, 2" wide at the hub)
ARM_HUB_R = 1.0 * IN                # arm hub boss, 2" across
ARM_TIP_R = 14.0                    # arm tip boss (assumed)
SPLINE_R = 1.13 * IN / 2.0          # 48-spline bar end / arm hub bore, 1.13" OD (arm bore is cut to the bar end)
ROLLER_R, ROLLER_W = 15.0, 26.6     # roller on the arm tip, centred on the spring perch, inboard of the arm
SADDLE_T = 1.0 * IN                 # custom axle bracket: saddle plate on the axle's spring pad (roller bearing surface), plus risers
AX_FLAT_TOP = axle_top(320.0)       # top of the axle's flared spring pad (the saddle plate sits on it)
AX_PAD_T = 12.7                     # spring pad plate thickness on the axle (see front axle.FCStd, SpringPad)
ROLLER_PIN_R = 6.35                 # 1/2" roller pin (tip hole size assumed)
SHOCK_TOWER_Y = Y_RAIL_FRONT + 75.0 # on the rail, just behind the front crossmember
SHOCK_EYE_Y = FA_Y1 + 11.6          # lower shock eye, against the back face of the axle
# Split wishbones: one rod per side, a single heim on the pad bracket and a single heim on a
# bracket standing out from the rail. The rod stays at the perch X, outboard of the torsion arm
# (the arm fills the gap between the rail web and the perch back to the bar).
WB_LEN = 28.0 * IN                  # eye to eye
WB_TUBE_R = 0.625 * IN              # placeholder: 1-1/4" OD tube
WB_HEIM_R = 14.0                    # heim housing radius
WB_HEIM_HALF = WB_TUBE_R + 1.0      # heim housing half-width
WB_AX_Y = Y_FA + 72.0               # heim behind the pad (the pad's rear edge is at Y_FA + 50)
WB_AX_Z = AX_FLAT_TOP - 6.0         # just below the pad top, above the panhard
WB_FR_X = PERCH_X                   # frame heim at the perch X, clear of the torsion arm
WB_FR_Z = WB_AX_Z                   # frame heim level with the axle heim; the bracket drops to it from the web
_wb_dz = WB_FR_Z - WB_AX_Z
WB_FR_Y = WB_AX_Y + math.sqrt(WB_LEN ** 2 - _wb_dz ** 2)
PIN_R = 7.9                         # 5/8" pins
PAN_TUBE_R = 0.625 * IN / 2.0       # 5/8" tube
PAN_BOLT_R = 0.25 * IN              # 1/2" bolts and heims
PAN_HEIM_R, PAN_HEIM_HALF = 12.0, 8.0   # heim housing radius and half-width (assumed)
PAN_AX_X = PERCH_X                  # axle end: the left spring-pad bracket
PAN_FR_X = 0.0                      # frame end: center of the frame
# The front is inboard of the spring pads, so it can sit below the pad top. The panhard
# is ahead of the rails, so its height is the bottom of the front crossmember.
Z_F = AX_FLAT_TOP + 10.0
PAN_Z = Z_F - CM_D / 2.0 - PAN_HEIM_R - 2.0

CM_YS = [Y_REAR_AXLE if y is None else y for y in CM_YS]

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
PARTS, HOLES, RIVETS, GROUP_ORDER = {}, {}, {}, []

def add(key, shape, label, group, rgb=None):
    PARTS[key] = dict(shape=shape, label=label, group=group, rgb=rgb)
    if group not in GROUP_ORDER:
        GROUP_ORDER.append(group)

def cylc(c, axis, r, length):
    """Cylinder of radius r and given length, centered on point c, along axis."""
    a = V(axis); a.normalize()
    return Part.makeCylinder(r, length, c - a * (length / 2.0), a)

def cyl2(p0, p1, r):
    d = p1 - p0
    return Part.makeCylinder(r, d.Length, p0, d)

def heim_rod(p0, p1, tube_r, heim_r, heim_half, pin_axis):
    """Tube between two heim housings. The housings are cylinders along pin_axis."""
    return fuse_all([cyl2(p0, p1, tube_r),
                     cylc(p0, pin_axis, heim_r, 2 * heim_half),
                     cylc(p1, pin_axis, heim_r, 2 * heim_half)])

def boxr(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def prism(pts, vec):
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(vec)

def hex_nut(center, axis, across_flats, thickness):
    """Hex across `across_flats`, `thickness` along `axis`, centered on `center`."""
    axis = V(axis)
    axis.normalize()
    tmp = EX if abs(axis.x) < 0.9 else EY
    u = axis.cross(tmp)
    u.normalize()
    v = axis.cross(u)
    v.normalize()
    r = across_flats / math.sqrt(3.0)
    base = center - axis * (thickness / 2.0)
    pts = [base + u * (r * math.cos(math.radians(60 * i + 30)))
           + v * (r * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    return prism(pts, axis * thickness)

def fuse_all(shapes):
    s = shapes[0]
    for o in shapes[1:]:
        s = s.fuse(o)
    try:                                   # tidy up, but only keep the result if no volume was lost
        v0 = s.Volume
        r = s.copy().removeSplitter()
        if not r.isNull() and r.isValid() and abs(r.Volume - v0) < 1e-4 * v0:
            s = r
    except Exception:
        pass
    return s

def drill(key, c, axis, r, length):
    HOLES.setdefault(key, []).append(cylc(c, axis, r, length))

def joint(origin, axis, grip, group, keys):
    """3/8" rivet: head at `origin`, shank runs along `axis` through `grip`; drills the parts in `keys`."""
    a = V(axis); a.normalize()
    hole = Part.makeCylinder(HOLE_R, grip + 1.0, origin - a * 0.5, a)
    for k in keys:
        HOLES.setdefault(k, []).append(hole)
    RIVETS.setdefault(group, []).extend([
        Part.makeCylinder(RIV_R, grip, origin, a),
        Part.makeCone(HEAD_R, HEAD_R2, HEAD_H, origin, a * -1),
        Part.makeCylinder(TAIL_R, TAIL_H, origin + a * grip, a)])

# --------------------------------------------------------------------------
# frame rails: mitred sweep of a C-channel along a poly-line centerline
# --------------------------------------------------------------------------
def c_points(c, up, inward, D, BF, TW, TF):
    def pt(t, b):
        return c + inward * (-BF / 2.0 + t) + up * b
    h = D / 2.0
    return [pt(0, -h), pt(BF, -h), pt(BF, -h + TF), pt(TW, -h + TF),
            pt(TW, h - TF), pt(BF, h - TF), pt(BF, h), pt(0, h)]

def segment(P0, P1, side, ext0, ext1):
    d = P1 - P0
    L = d.Length
    d.normalize()
    up = EZ - d * EZ.dot(d)
    up.normalize()
    lat = d.cross(up)
    inward = lat if lat.x * side < 0 else lat * -1
    pts = c_points(P0 - d * ext0, up, inward, RAIL_D, RAIL_BF, RAIL_TW, RAIL_TF)
    return prism(pts, d * (L + ext0 + ext1))

def mitre_box(J, n, remove_positive):
    big = 3000.0
    b = Part.makeBox(big, 2 * big, 2 * big, V(0, -big, -big))
    b.Placement = Placement(J, Rotation(EX, n if remove_positive else n * -1))
    return b

def _ford_taper(t):
    """Width fraction from the front crossmember (0) to the hip (1). Already narrowing at the
    front, steepest through the middle, and tangent to the parallel rear rails at the hip.
    It stays narrow past the wishbones so the rails remain inboard of them."""
    return 0.40 * t - 1.465920 * t ** 2 + 5.731840 * t ** 3 - 3.665920 * t ** 4

def rail_xc_at(y):
    """Rail centreline |X| at Y. Gentle taper from the hip forward, full width from the hip back."""
    if y >= Y_KICK0:
        return X_C_REAR
    t = (y - Y_RAIL_FRONT) / (Y_KICK0 - Y_RAIL_FRONT)
    if t <= 0.0:
        return X_C_FRONT
    return X_C_FRONT + (X_C_REAR - X_C_FRONT) * _ford_taper(t)

def rail_z_at(y):
    """Rail centreline Z at Y. Level, then the straight kick-up, then the high rear section."""
    if y <= Y_KICK0:
        return Z_F
    if y >= Y_KICK1:
        return Z_R
    t = (y - Y_KICK0) / (Y_KICK1 - Y_KICK0)
    return Z_F + (Z_R - Z_F) * t

def rail_frame(y, side):
    """Point on one rail centreline, with rearward tangent, inward (toward the car centre) and up."""
    dy = 2.0
    d = V(side * (rail_xc_at(y + dy) - rail_xc_at(y - dy)), 2.0 * dy,
          rail_z_at(y + dy) - rail_z_at(y - dy))
    d.normalize()
    up = EZ - d * EZ.dot(d)
    up.normalize()
    lat = d.cross(up)
    inward = lat if lat.x * side < 0 else lat * -1
    return V(side * rail_xc_at(y), y, rail_z_at(y)), d, inward, up

def rail_path(side):
    steps = 24
    ys = [Y_RAIL_FRONT + (Y_KICK0 - Y_RAIL_FRONT) * i / float(steps) for i in range(steps + 1)]
    ys.extend((Y_KICK1, Y_RAIL_END))
    return [V(side * rail_xc_at(y), y, rail_z_at(y)) for y in ys]

def build_rail(side):
    path = rail_path(side)
    n = len(path) - 1
    segs = [segment(path[i], path[i + 1], side, 300.0 if i > 0 else 0.0,
                    300.0 if i < n - 1 else 0.0) for i in range(n)]
    for i in range(1, n):
        d0 = path[i] - path[i - 1]; d0.normalize()
        d1 = path[i + 1] - path[i]; d1.normalize()
        nv = d0 + d1; nv.normalize()
        segs[i - 1] = segs[i - 1].cut(mitre_box(path[i], nv, True))
        segs[i] = segs[i].cut(mitre_box(path[i], nv, False))
    return fuse_all(segs)

# rail section helpers (valid on the flat sections), for the LEFT rail with centerline x = xc
def x_wo(xc):  return xc + RAIL_BF / 2.0                 # web outer face
def x_wi(xc):  return xc + RAIL_BF / 2.0 - RAIL_TW       # web inner face

def web_strip(side, y0, y1, z0, z1, on_inner, thick):
    """Plate following the tapering web, `thick` mm off the inner face (or the outer face)."""
    bits, y, step = [], y0, 10.0
    while y < y1 - 1e-6:
        yb = min(y + step, y1)
        c, d, inv, _up = rail_frame((y + yb) / 2.0, side)
        face = c + inv * ((-RAIL_BF / 2.0 + RAIL_TW) if on_inner else -RAIL_BF / 2.0)
        span = (yb - y) + 1.0
        o = face - d * (span / 2.0) + EZ * (z0 - c.z)
        bits.append(prism([o, o + d * span, o + d * span + EZ * (z1 - z0), o + EZ * (z1 - z0)],
                          inv * (thick if on_inner else -thick)))
        y = yb
    return fuse_all(bits)

SIDES = {'L': +1, 'R': -1}
GREY_RAIL, GREY_CM = (0.33, 0.34, 0.37), (0.45, 0.46, 0.5)
DARK, STEEL, RED = (0.2, 0.2, 0.22), (0.55, 0.57, 0.6), (0.6, 0.25, 0.2)
NAME = {'L': 'left', 'R': 'right'}

for sk, s in SIDES.items():
    add('rail_' + sk, build_rail(s), 'Frame rail - ' + NAME[sk], 'Rails', GREY_RAIL)

# --------------------------------------------------------------------------
# crossmembers (C3, end plates nest in the rail channel and are riveted to the rail web)
# --------------------------------------------------------------------------
def _outboard_of(origin, inward):
    """A solid covering the outboard side of the plane through origin (normal `inward`, toward centre)."""
    big = 5000.0
    box = Part.makeBox(big, big, big, V(-big / 2.0, -big / 2.0, 0.0))
    box.Placement = Placement(origin, Rotation(EZ, inward * -1))
    return box

for i, ycm in enumerate(CM_YS, 1):
    zc = rail_z_at(ycm)
    # channel runs across the car and is trimmed to each rail's web, which is angled where the rails taper
    half = rail_xc_at(ycm) + 80.0
    h = CM_D / 2.0
    y0, y1 = ycm - CM_TW / 2.0, ycm + CM_TW / 2.0
    yf = ycm - CM_TW / 2.0 + CM_BF
    pts = [V(-half, y0, zc - h), V(-half, yf, zc - h), V(-half, yf, zc - h + CM_TF),
           V(-half, y1, zc - h + CM_TF), V(-half, y1, zc + h - CM_TF), V(-half, yf, zc + h - CM_TF),
           V(-half, yf, zc + h), V(-half, y0, zc + h)]
    channel = prism(pts, V(2 * half, 0, 0))
    plates = []
    ends = []
    for s in (+1, -1):
        c, d, inward, up = rail_frame(ycm, s)
        face = c + inward * (-RAIL_BF / 2.0 + RAIL_TW)       # inner face of the web
        channel = channel.cut(_outboard_of(face + inward * 3.0, inward))
        fwd = 50.0                                            # the plate stays on the rail, not ahead of its front end
        if d.y > 0.2:
            fwd = max(0.0, min(50.0, (c.y - Y_RAIL_FRONT) / d.y - 1.0))
        o = face + inward * 0.4 - d * fwd - up * h
        plates.append(prism([o, o + d * (fwd + 50.0), o + d * (fwd + 50.0) + up * CM_D, o + up * CM_D], inward * TP))
        ends.append((s, c, d, inward, up))
    key = 'cm%d' % i
    add(key, fuse_all([channel] + plates), 'Crossmember %d (Y=%d)' % (i, round(ycm)), 'Crossmembers', GREY_CM)
    for s, c, d, inward, up in ends:
        sk = 'L' if s > 0 else 'R'
        stations = [dy for dy in (-30.0, 30.0) if (c + d * dy).y >= Y_RAIL_FRONT + 8.0]
        if len(stations) < 2:                                 # the front crossmember has no rail ahead of it
            stations = [14.0, 42.0]
        for dy in stations:
            for dz in (-20.0, 20.0):
                joint(c + d * dy + up * dz + inward * (-RAIL_BF / 2.0), inward, RAIL_TW + TP,
                      'Rivets - crossmembers', ['rail_' + sk, key])

# --------------------------------------------------------------------------
# rear leaf springs, U-bolts, hangers, shackles
# --------------------------------------------------------------------------
YC = Y_REAR_AXLE
ZC_ARC = PAD_TOP_Z - LEAF_RB                           # center of the leaf arcs (far below the spring)

def leaf(xc, i, half_len):
    r_in = LEAF_RB + LEAF_T * i
    r_out = r_in + LEAF_T
    th = half_len / (r_in + LEAF_T / 2.0)
    x0 = xc - SPRING_W / 2.0
    def P(phi, r):
        return V(x0, YC + r * math.sin(phi), ZC_ARC + r * math.cos(phi))
    edges = Part.__sortEdges__([
        Part.Arc(P(-th, r_in), P(0, r_in), P(th, r_in)).toShape(),
        Part.makeLine(P(th, r_in), P(th, r_out)),
        Part.Arc(P(th, r_out), P(0, r_out), P(-th, r_out)).toShape(),
        Part.makeLine(P(-th, r_out), P(-th, r_in))])
    return Part.Face(Part.Wire(edges)).extrude(V(SPRING_W, 0, 0))

R_MID_MAIN = LEAF_RB + LEAF_T * 4.5
TH_MAIN = LEAF_HALF[-1] / R_MID_MAIN
EYE_DY = R_MID_MAIN * math.sin(TH_MAIN)
EYE_Z = ZC_ARC + R_MID_MAIN * math.cos(TH_MAIN)
Y_EYE_F, Y_EYE_R = YC - EYE_DY, YC + EYE_DY
SHACKLE_UP_DY, SHACKLE_UP_Z = -36.0, 145.0             # upper shackle pin relative to the rear eye

def build_spring(xc):
    x0 = xc - SPRING_W / 2.0
    leaves = []
    for i, hl in enumerate(LEAF_HALF):
        L = leaf(xc, i, hl)
        if i == len(LEAF_HALF) - 1:
            for ey in (Y_EYE_F, Y_EYE_R):
                L = L.fuse(Part.makeCylinder(20.65, SPRING_W, V(x0, ey, EYE_Z), EX))
            for ey in (Y_EYE_F, Y_EYE_R):
                L = L.cut(Part.makeCylinder(14.3, SPRING_W, V(x0, ey, EYE_Z), EX))
        leaves.append(L)
    for ey in (Y_EYE_F, Y_EYE_R):                      # eye bushings
        leaves.append(Part.makeCylinder(14.3, SPRING_W, V(x0, ey, EYE_Z), EX).cut(
            Part.makeCylinder(8.0, SPRING_W, V(x0, ey, EYE_Z), EX)))
    leaves.append(Part.makeCylinder(4.76, 5 * LEAF_T + 6.35, V(xc, YC, PAD_TOP_Z), EZ))               # center bolt
    leaves.append(Part.makeCylinder(8.0, 6.0, V(xc, YC, PAD_TOP_Z + 5 * LEAF_T + 6.35), EZ))          # bolt head
    return Part.makeCompound(leaves)

def build_ubolts(xc):
    top_z = PAD_TOP_Z + 5 * LEAF_T                     # top of the pack at the axle
    pl = 38.1
    bot = -AXLE_TUBE_HALF - 6.35
    parts = [boxr(xc - pl, xc + pl, YC - 57.15, YC + 57.15, top_z, top_z + 6.35),                  # top plate
             boxr(xc - pl, xc + pl, YC - 57.15, YC + 57.15, bot, -AXLE_TUBE_HALF)]                 # bottom plate
    zr = top_z + 6.35 + 6.35
    for dy in (-44.5, 44.5):
        parts.append(cyl2(V(xc - 32.4, YC + dy, zr), V(xc + 32.4, YC + dy, zr), 6.35))             # U-bolt bend
        for dx in (-32.4, 32.4):
            parts.append(cyl2(V(xc + dx, YC + dy, zr), V(xc + dx, YC + dy, bot - 22), 6.35))
            parts.append(Part.makeCylinder(11.0, 10.0, V(xc + dx, YC + dy, bot - 10), EZ))         # nut
    return Part.makeCompound(parts)

Z_RAIL_BOT_R = Z_R - RAIL_D / 2.0                      # underside of the rear rail
Z_TOPPLATE = Z_RAIL_BOT_R - TP                          # underside of hanger top plates

def side_plate_yz(xa, xb, pts_yz):
    return prism([V(xa, y, z) for y, z in pts_yz], V(xb - xa, 0, 0))

for sk, s in SIDES.items():
    xc = s * X_C_REAR
    nm = NAME[sk]
    add('spring_' + sk, build_spring(xc), 'Leaf spring - ' + nm, 'Rear suspension', DARK)
    add('ubolts_' + sk, build_ubolts(xc), 'U-bolts and plates - ' + nm, 'Rear suspension', STEEL)

    # fixed front hanger: inverted-U bracket straddling the spring, riveted to the rail's bottom flange
    gap = 26.4
    pa = sorted((xc - gap - TP, xc - gap))
    pb = sorted((xc + gap, xc + gap + TP))
    yh = Y_EYE_F
    topp = boxr(pa[0], pb[1], yh - 60, yh + 60, Z_TOPPLATE, Z_RAIL_BOT_R)
    sp = [(yh - 55, Z_TOPPLATE), (yh + 55, Z_TOPPLATE), (yh + 26, EYE_Z - 24), (yh - 26, EYE_Z - 24)]
    key = 'fhanger_' + sk
    add(key, fuse_all([topp, side_plate_yz(pa[0], pa[1], sp), side_plate_yz(pb[0], pb[1], sp)]),
        'Front spring hanger - ' + nm, 'Rear suspension', RED)
    drill(key, V(xc, yh, EYE_Z), EX, 8.0, 120)
    for dx in (-8.0, 8.0):
        for dy in (-35.0, 35.0):
            joint(V(xc + dx, yh + dy, Z_TOPPLATE), EZ, TP + RAIL_TF, 'Rivets - spring hangers', ['rail_' + sk, key])
    add('fpin_' + sk, Part.makeCompound([cylc(V(xc, yh, EYE_Z), EX, 7.9, 2 * (gap + TP) + 4),
                                         cylc(V(xc - (gap + TP + 5), yh, EYE_Z), EX, 12.7, 8),
                                         cylc(V(xc + (gap + TP + 5), yh, EYE_Z), EX, 12.7, 8)]),
        'Front spring pin - ' + nm, 'Rear suspension', STEEL)

    # rear shackle: two plates outside the spring eye, hanger bracket outside the shackle
    sg = 25.9
    sa = sorted((xc - sg - TP, xc - sg))
    sb = sorted((xc + sg, xc + sg + TP))
    p_low = (Y_EYE_R, EYE_Z)
    p_up = (Y_EYE_R + SHACKLE_UP_DY, SHACKLE_UP_Z)
    dvec = (p_up[0] - p_low[0], p_up[1] - p_low[1])
    ln = math.hypot(*dvec)
    nrm = (-dvec[1] / ln * 15.9, dvec[0] / ln * 15.9)
    quad = [(p_low[0] + nrm[0], p_low[1] + nrm[1]), (p_up[0] + nrm[0], p_up[1] + nrm[1]),
            (p_up[0] - nrm[0], p_up[1] - nrm[1]), (p_low[0] - nrm[0], p_low[1] - nrm[1])]
    key = 'shackle_' + sk
    add(key, Part.makeCompound([side_plate_yz(sa[0], sa[1], quad), side_plate_yz(sb[0], sb[1], quad)]),
        'Rear shackle - ' + nm, 'Rear suspension', STEEL)
    for p in (p_low, p_up):
        drill(key, V(xc, p[0], p[1]), EX, 8.0, 120)
    ha = sorted((xc - sg - TP - 0.5 - TP, xc - sg - TP - 0.5))
    hb = sorted((xc + sg + TP + 0.5, xc + sg + TP + 0.5 + TP))
    yu = p_up[0]
    topp = boxr(ha[0], hb[1], yu - 45, yu + 45, Z_TOPPLATE, Z_RAIL_BOT_R)
    sp = [(yu - 45, Z_TOPPLATE), (yu + 45, Z_TOPPLATE), (yu + 22, p_up[1] - 22), (yu - 22, p_up[1] - 22)]
    key = 'shhanger_' + sk
    add(key, fuse_all([topp, side_plate_yz(ha[0], ha[1], sp), side_plate_yz(hb[0], hb[1], sp)]),
        'Shackle hanger - ' + nm, 'Rear suspension', RED)
    drill(key, V(xc, p_up[0], p_up[1]), EX, 8.0, 120)
    for dx in (-8.0, 8.0):
        for dy in (-30.0, 30.0):
            joint(V(xc + dx, yu + dy, Z_TOPPLATE), EZ, TP + RAIL_TF, 'Rivets - spring hangers', ['rail_' + sk, key])
    span = 2 * (sg + TP + 0.5 + TP + 5)
    add('spins_' + sk, Part.makeCompound([
        cylc(V(xc, p_low[0], p_low[1]), EX, 7.9, 2 * (sg + TP) + 10),
        cylc(V(xc, p_up[0], p_up[1]), EX, 7.9, span),
        cylc(V(xc - span / 2.0, p_up[0], p_up[1]), EX, 12.7, 8), cylc(V(xc + span / 2.0, p_up[0], p_up[1]), EX, 12.7, 8),
        cylc(V(xc - (sg + TP + 5), p_low[0], p_low[1]), EX, 12.7, 8),
        cylc(V(xc + (sg + TP + 5), p_low[0], p_low[1]), EX, 12.7, 8)]),
        'Shackle pins - ' + nm, 'Rear suspension', STEEL)

# --------------------------------------------------------------------------
# front transverse torsion bars: parallel to the axle, set back in the frame. Each bar passes through its own rail
# to a custom torsion arm outside the frame. The bars are stacked: the left bar sits one stack pitch above the right,
# so the two equal-length arms reach the roller at slightly different angles and nearly the same lever.
# --------------------------------------------------------------------------
BAR_STACK = 1.25 * IN               # vertical pitch of the stacked bars: 1" bar plus clearance
SADDLE_TOP = AX_FLAT_TOP + SADDLE_T
zr, yr = SADDLE_TOP + ROLLER_R, Y_FA
# Upper bar stays below the top flange. The lower bar is one pitch under it, still above the
# roller, so that arm climbs off the U-bolts on its way back to the frame.
_bar_top = Z_F + RAIL_D / 2.0 - RAIL_TF - BAR_R - 2.0
BAR_Z = _bar_top - BAR_STACK
BAR_ZS = {'L': BAR_Z + BAR_STACK, 'R': BAR_Z}   # bar axis height, by side
ARM_WEB_GAP = 14.0                  # torsion arm inner face to the rail web's outer face (clears the rivet heads)
# the roller rests on the top of the custom axle bracket's saddle plate, centred on the spring perch. With equal arm
# lengths, each bar's Y position follows from its height above the roller
BAR_Y = {sk: yr + math.sqrt(ARM_CC[sk] ** 2 - (BAR_ZS[sk] - zr) ** 2) for sk in SIDES}
XC_BAR = rail_xc_at(sum(BAR_Y.values()) / len(BAR_Y))   # the rail has already started to widen here

def bar_plates(sw):
    """Plate on the inside of the web of rail `sw`, bored for both bars. This rail's own bar bears on it and the
    opposite bar is anchored to it, so the two stacked bores share one plate. The rivets sit between and outside
    the bores."""
    ys, zs = [BAR_Y[k] for k in SIDES], [BAR_ZS[k] for k in SIDES]
    web_lo = Z_F - RAIL_D / 2.0 + RAIL_TF + 1.0          # stay off the flanges
    web_hi = Z_F + RAIL_D / 2.0 - RAIL_TF - 1.0
    z0, z1 = max(min(zs) - 13.5, web_lo), min(max(zs) + 16.0, web_hi)
    plate = web_strip(sw, min(ys) - 28.0, max(ys) + 28.0, z0, z1, True, TP)
    for k in SIDES:
        cy, _d, inv, _up = rail_frame(BAR_Y[k], sw)
        mid = cy + inv * (-RAIL_BF / 2.0 + RAIL_TW + TP / 2.0)
        plate = plate.cut(cylc(V(mid.x, BAR_Y[k], BAR_ZS[k]), EX, BAR_R + 0.3, 80))
    side = 'L' if sw > 0 else 'R'
    add('tplate_' + side, plate, 'Torsion bar bearing and anchor plate - ' + NAME[side], 'Front suspension', RED)
    for yv in (min(ys) - 23.5, max(ys) + 23.5):
        cy, _d, inv, _up = rail_frame(yv, sw)
        org = cy + inv * (-RAIL_BF / 2.0)
        for zv in (max(min(zs) - 5.0, web_lo + 6.0), min(max(zs) + 10.0, web_hi - 6.0)):
            joint(V(org.x, org.y, zv), inv, RAIL_TW + TP, 'Rivets - front suspension',
                  ['rail_' + side, 'tplate_' + side])

bar_plates(+1.0)
bar_plates(-1.0)
for sk, s in SIDES.items():
    nm = NAME[sk]
    yb, zb = BAR_Y[sk], BAR_ZS[sk]
    xr = s * PERCH_X                                     # roller centre: over the spring pad
    xroll0 = xr - s * ROLLER_W / 2.0                     # inner face of the roller
    xwi_f, xwo_f = x_wi(rail_xc_at(yb)), x_wo(rail_xc_at(yb))
    xi0 = s * (xwo_f + ARM_WEB_GAP)                      # inner face of the arm: just outside the rail web (the arm is inboard of the roller)
    xi1 = xi0 + s * ARM_T                                # outer face of the arm

    # torsion bar: anchored on the opposite rail, through the bores of both bearing plates and the web of this rail;
    # the splined end (1.13") sits in the arm hub
    x_start = -s * xwi_f
    x_end = xi1 + s * 4.0
    x_stub = xi0 - s * 4.0
    bar = Part.makeCylinder(BAR_R, abs(x_stub - x_start), V(x_start, yb, zb), V(s, 0, 0)).fuse(
        Part.makeCylinder(SPLINE_R, abs(x_end - x_stub), V(x_stub, yb, zb), V(s, 0, 0)))
    add('tbar_' + sk, bar, 'Torsion bar - ' + nm, 'Front suspension', STEEL)
    drill('rail_' + sk, V(s * (xwi_f + xwo_f) / 2.0, yb, zb), EX, BAR_R + 0.3, 20.0)

    # custom torsion arm: the hub clamps the bar end outside the rail and the arm runs forward (perpendicular to the
    # axle) over the axle end. The roller on the tip sits inboard of the arm. Nothing is fastened to the axle: the axle
    # pushes up on the roller and the bar holds the arm down onto it.
    u = V(0, yr - yb, zr - zb)
    L = u.Length
    u.normalize()
    n = V(0, -u.z, u.y)

    def at(d, k, x):
        """Point d along the arm from the hub centre, k across it, in the plane X = x."""
        return V(x, yb + u.y * d + n.y * k, zb + u.z * d + n.z * k)

    def half_w(d):
        return ARM_HUB_R + (ARM_TIP_R - ARM_HUB_R) * d / L

    body = prism([at(0, ARM_HUB_R, xi0), at(L, ARM_TIP_R, xi0), at(L, -ARM_TIP_R, xi0), at(0, -ARM_HUB_R, xi0)],
                 V(s * ARM_T, 0, 0))
    body = body.fuse(Part.makeCylinder(ARM_HUB_R, ARM_T, V(xi0, yb, zb), V(s, 0, 0)))
    body = body.fuse(Part.makeCylinder(ARM_TIP_R, ARM_T, V(xi0, yr, zr), V(s, 0, 0)))
    web_t = 6.0                                          # I-beam: a 6 mm web between 5 mm rims, pocketed both sides
    pocket_d = (ARM_T - web_t) / 2.0
    d1, d2 = ARM_HUB_R + 7.0, L - ARM_TIP_R - 5.0
    for xf, sgn in ((xi0, 1.0), (xi1, -1.0)):
        pk = [at(d1, half_w(d1) - 5.0, xf), at(d2, half_w(d2) - 5.0, xf),
              at(d2, -(half_w(d2) - 5.0), xf), at(d1, -(half_w(d1) - 5.0), xf)]
        body = body.cut(prism(pk, V(s * sgn * pocket_d, 0, 0)))
    body = body.cut(Part.makeCylinder(SPLINE_R, ARM_T + 20.0, V(xi0 - s * 10.0, yb, zb), V(s, 0, 0)))
    body = body.cut(cylc(V(xi0, yr, zr), EX, ROLLER_PIN_R, 200))
    body = body.cut(boxr(*sorted((xi0, xi1)), yb, yb + ARM_HUB_R + 2.0, zb - 1.0, zb + 1.0))   # clamp slit
    xmid, y_pb = (xi0 + xi1) / 2.0, yb + 20.0
    body = body.cut(cylc(V(xmid, y_pb, zb), EZ, 4.0, 60))                                            # pinch bolt hole
    add('tarm_' + sk, body, 'Torsion arm (custom 16.5 in) - ' + nm, 'Front suspension', RED)
    add('tpinch_' + sk, cylc(V(xmid, y_pb, zb), EZ, 4.0, 34.0), 'Arm pinch bolt (shank) - ' + nm,
        'Front suspension', STEEL)
    add('roller_' + sk, Part.makeCylinder(ROLLER_R, ROLLER_W, V(xroll0, yr, zr), V(s, 0, 0)).cut(
        cylc(V(xr, yr, zr), EX, ROLLER_PIN_R, 200)), 'Arm roller - ' + nm, 'Front suspension', DARK)
    add('rollerpin_' + sk, Part.makeCylinder(ROLLER_PIN_R, abs(xr + s * ROLLER_W / 2.0 - xi0) + 6.0,
                                             V(xi0 - s * 3.0, yr, zr), V(s, 0, 0)),
        'Arm roller pin - ' + nm, 'Front suspension', STEEL)
    add('rollerspacer_' + sk, Part.makeCylinder(ROLLER_PIN_R + 5.0, abs(xroll0 - xi1), V(xi1, yr, zr), V(s, 0, 0)).cut(
        cylc(V(xr, yr, zr), EX, ROLLER_PIN_R, 200)), 'Arm roller spacer - ' + nm, 'Front suspension', STEEL)

    # shock: from the axle's own shock-mount hole (eye against the back face) up to the tower top
    xu, zu = s * SHOCK_TOP_X, Z_F + 360.0
    L0, U0 = V(s * SHOCK_AX_X, SHOCK_EYE_Y, SHOCK_AX_Z), V(xu, SHOCK_TOWER_Y, zu)
    dd = U0 - L0
    dl = dd.Length
    dn = V(dd); dn.normalize()
    shock = [cylc(L0, EY, 14.3, 22.2), cylc(U0, EY, 14.3, 22.2),
             Part.makeCylinder(6.35, 110.0, L0 + dn * 14.3, dn),
             Part.makeCylinder(15.0, dl - 30.0 - 124.3, L0 + dn * 124.3, dn),
             Part.makeCylinder(6.35, 15.7, U0 - dn * 30.0, dn)]          # neck up to the top eye
    add('shock_' + sk, Part.makeCompound(shock), 'Front shock - ' + nm, 'Front suspension', DARK)
    drill('shock_' + sk, L0, EY, 8.0, 60)
    drill('shock_' + sk, U0, EY, 8.0, 60)

    # lower shock pin: through the axle's shock-mount hole, with the head on the back
    xsp = s * SHOCK_AX_X
    y_pin0, y_pin1 = FA_Y0 - 10.0, SHOCK_EYE_Y + 11.1
    add('shockpin_' + sk, Part.makeCompound([
        Part.makeCylinder(PIN_R, y_pin1 - y_pin0, V(xsp, y_pin0, SHOCK_AX_Z), EY),
        Part.makeCylinder(12.7, 8.0, V(xsp, y_pin1, SHOCK_AX_Z), EY)]),
        'Shock pin - ' + nm, 'Front suspension', STEEL)

# --------------------------------------------------------------------------
# front split wishbones and shock towers
# --------------------------------------------------------------------------
def xbox(xa_, xb_, y0, y1, z0, z1):
    """Box spanning two X values (in either order)."""
    return boxr(min(xa_, xb_), max(xa_, xb_), y0, y1, z0, z1)

# shock towers: one tubular frame for both sides - feet on the rail tops, two legs per side, a Y tube
# at the top of each leg pair, a cross brace across the car, and ears that hold the top of each shock
LEG_R = 0.5 * IN                     # 1" tube
ZB = Z_F + 360.0 + 32.0              # height of the tower top tubes and cross brace
XC_TOWER = rail_xc_at(SHOCK_TOWER_Y)
tower = []
for sk, s in SIDES.items():
    nm = NAME[sk]
    xu, zu = s * SHOCK_TOP_X, Z_F + 360.0
    zt = Z_F + RAIL_D / 2.0          # top of the rail
    tower.append(xbox(s * XC_TOWER - 22.0, s * XC_TOWER + 22.0, SHOCK_TOWER_Y - 50.0, SHOCK_TOWER_Y + 50.0,
                      zt, zt + TP))                                    # foot on the rail top
    for d in (-1.0, 1.0):
        yl = SHOCK_TOWER_Y + d * 46.0
        tower.append(cyl2(V(s * XC_TOWER, yl, zt + TP), V(xu, yl, ZB), LEG_R))      # leg (starts on the foot)
        ya, yb = sorted((SHOCK_TOWER_Y + d * 12.0, SHOCK_TOWER_Y + d * (12.0 + TP)))
        tower.append(boxr(xu - 20.0, xu + 20.0, ya, yb, zu - 10.0, ZB))              # shock ear, above the rod end
        for dx in (-8.0, 8.0):                                         # rivets into the rail top
            joint(V(s * XC_TOWER + dx, SHOCK_TOWER_Y + d * 24.0, zt + TP), V(0, 0, -1), TP + RAIL_TF,
                  'Rivets - front suspension', ['rail_' + sk, 'shocktower'])
    tower.append(cyl2(V(xu, SHOCK_TOWER_Y - 46.0, ZB), V(xu, SHOCK_TOWER_Y + 46.0, ZB), LEG_R))   # top tube
    drill('shocktower', V(xu, SHOCK_TOWER_Y, zu), EY, 8.0, 60)
    add('shocktoppin_' + sk, cylc(V(xu, SHOCK_TOWER_Y, zu), EY, PIN_R, 2 * (12.0 + TP)),
        'Shock top pin - ' + nm, 'Front suspension', STEEL)
tower.append(cyl2(V(-SHOCK_TOP_X, SHOCK_TOWER_Y, ZB), V(SHOCK_TOP_X, SHOCK_TOWER_Y, ZB), LEG_R))  # cross brace
add('shocktower', fuse_all(tower), 'Shock towers (tubing, both sides)', 'Front suspension', RED)

for sk, s in SIDES.items():
    nm = NAME[sk]
    # split wishbone: one rod per side. The axle heim is on the pad bracket; the frame heim is outboard of the
    # rail, on a bracket riveted to the web. A transverse pin at each end.
    A_wb = V(s * PERCH_X, WB_AX_Y, WB_AX_Z)
    F_wb = V(s * WB_FR_X, WB_FR_Y, WB_FR_Z)
    key = 'wb_' + sk
    add(key, heim_rod(A_wb, F_wb, WB_TUBE_R, WB_HEIM_R, WB_HEIM_HALF, EX),
        'Split wishbone - ' + nm, 'Front suspension', STEEL)
    drill(key, A_wb, EX, PIN_R, 80)
    drill(key, F_wb, EX, PIN_R, 80)

    # frame bracket: plate on the outside of the web, ears at the heim (level with the axle, below
    # the rail), and a gusset that drops from the web plate out to the ears. The heim is outboard of
    # the rail, behind the torsion bar.
    xfr = s * WB_FR_X
    ear = WB_HEIM_HALF + TP / 2.0
    y0b, y1b = WB_FR_Y - 28.0, WB_FR_Y + 40.0
    web_lo = Z_F - RAIL_D / 2.0 + RAIL_TF + 2.0          # stay off the flanges
    web_hi = Z_F + RAIL_D / 2.0 - RAIL_TF - 2.0
    z_plate0 = max(web_lo, WB_FR_Z - 24.0)               # on the web, around the heim height
    z_plate1 = min(web_hi, WB_FR_Z + 24.0)
    web_pl = web_strip(s, y0b, y1b, z_plate0, z_plate1, False, TP)
    bc, _bd, binv, _bup = rail_frame(WB_FR_Y + WB_HEIM_R + 2.0 + TP / 2.0, s)
    bx = (bc + binv * (-RAIL_BF / 2.0)).x + s * 1.0     # just outboard of the web, where the rail is here
    bridge = boxr(*sorted((bx, xfr + s * (ear + TP))), WB_FR_Y + WB_HEIM_R + 2.0,
                  WB_FR_Y + WB_HEIM_R + 2.0 + TP, WB_FR_Z - 10.0, WB_FR_Z + 16.0)
    ears = []
    for dxy in (-ear, ear):
        xa, xb = sorted((xfr + s * (dxy - TP / 2.0), xfr + s * (dxy + TP / 2.0)))
        ears.append(boxr(xa, xb, WB_FR_Y - 18.0, WB_FR_Y + WB_HEIM_R + 2.0 + TP,
                         WB_FR_Z - 16.0, WB_FR_Z + 16.0))
    key_fr = 'wbfr_' + sk
    add(key_fr, fuse_all([web_pl, bridge] + ears), 'Wishbone frame bracket - ' + nm, 'Front suspension', RED)
    drill(key_fr, F_wb, EX, PIN_R, 160)
    for dy in (4.0, 28.0):
        cy, _dd, inv, _up = rail_frame(WB_FR_Y + dy, s)
        org = cy + inv * (-RAIL_BF / 2.0 - TP)            # outboard face of the plate; shank runs inward through it
        for rz in (Z_F - 28.0, Z_F - 8.0):               # on the web, above the bottom flange
            joint(V(org.x, org.y, rz), inv, TP + RAIL_TW,
                  'Rivets - front suspension', ['rail_' + sk, key_fr])
    add('wbpin_' + sk, cylc(F_wb, EX, PIN_R, 2 * (ear + TP / 2.0) + 6.0),
        'Wishbone frame pin - ' + nm, 'Front suspension', STEEL)

# --------------------------------------------------------------------------
# panhard: the front-most thing on the frame. Both ends are ahead of the rail ends, so the
# bar stays clear of the rails as the axle rises. The frame end is an adjustable heim.
# --------------------------------------------------------------------------
pan_xa, pan_xf = PAN_AX_X, PAN_FR_X
ear_dy = PAN_HEIM_HALF + TP / 2.0 + 1.0               # ear centres either side of the heim
ear_out = ear_dy + TP / 2.0
y_web = Y_RAIL_FRONT                                  # front face of the front crossmember, and of the rails
# Square to the car, just behind the spring pad: ahead of the rails, behind the axle beam.
pan_fr_y = (Y_FA + 50.0) + TP + PAN_HEIM_HALF + 2.0   # clear of the pad riser, still ahead of the rails
pan_ax_y = pan_fr_y
cm_bot = Z_F - CM_D / 2.0
P_AX = V(pan_xa, pan_ax_y, PAN_Z)
P_FR = V(pan_xf, pan_fr_y, PAN_Z)

def adjustable_panhard(p_ax, p_fr):
    """Fixed heim at the axle, tube, then a threaded shank, jam nut and heim at the frame."""
    axis = p_fr - p_ax
    axis.normalize()
    thread = 24.0
    shank_r = 0.50 * IN / 2.0
    tube_0 = p_ax + axis * (PAN_HEIM_R * 0.55)
    tube_1 = p_fr - axis * (PAN_HEIM_R * 0.45 + thread)
    parts = [cylc(p_ax, EY, PAN_HEIM_R, 2 * PAN_HEIM_HALF),
             cyl2(tube_0, tube_1, PAN_TUBE_R),
             cyl2(tube_1 - axis * 5.0, p_fr - axis * (PAN_HEIM_R * 0.35), shank_r),
             hex_nut(tube_1 + axis * 4.5, axis, 0.75 * IN, 5.5),
             cylc(p_fr, EY, PAN_HEIM_R, 2 * PAN_HEIM_HALF)]
    for i in range(4):                                    # crests on the exposed thread
        parts.append(cylc(tube_1 + axis * (9.0 + i * 3.4), axis, shank_r + 0.7, 1.1))
    return fuse_all(parts)

add('panhard', adjustable_panhard(P_AX, P_FR),
    'Panhard bar (adjustable heim at the frame)', 'Front suspension', STEEL)
drill('panhard', P_FR, EY, PAN_BOLT_R, 40)
drill('panhard', P_AX, EY, PAN_BOLT_R, 40)

# short bracket on the front face, at the bottom of the crossmember. The bar leaves toward +X,
# so the spine is on the other side. The web plate stops above the pin nut behind the rear ear.
spine_x1 = -(PAN_HEIM_R + 2.0)
spine_x0 = spine_x1 - TP
pan_fr = [boxr(-28.0, 22.0, y_web - TP, y_web, PAN_Z + 11.0, cm_bot + CM_TF)]
pan_fr.append(boxr(spine_x0, spine_x1, pan_fr_y - ear_out - 2.0, y_web, PAN_Z - 16.0, PAN_Z + 16.0))
pan_fr.append(boxr(spine_x0, 14.0, pan_fr_y - ear_dy - TP / 2.0, pan_fr_y - ear_dy + TP / 2.0,
                   PAN_Z - 16.0, PAN_Z + 16.0))
pan_fr.append(boxr(spine_x0, 14.0, pan_fr_y + ear_dy - TP / 2.0, pan_fr_y + ear_dy + TP / 2.0,
                   PAN_Z - 16.0, PAN_Z + 16.0))
add('panbk_fr', fuse_all(pan_fr), 'Panhard frame bracket (center)', 'Front suspension', RED)
drill('panbk_fr', P_FR, EY, PAN_BOLT_R, 50)
for dx in (-14.0, 14.0):
    c = V(dx, y_web - TP / 2.0, cm_bot + CM_TF / 2.0)
    drill('panbk_fr', c, EY, 4.2, TP + CM_TW + 8.0)
    drill('cm1', c, EY, 4.2, TP + CM_TW + 8.0)

# custom axle bracket on the spring pad: it clamps to the pad the way the original leaf spring did (saddle plate on the
# pad, two U-bolts through the pad's holes, a plate under the beam) and is centred on the pad. The top of the saddle is
# the bearing surface for the torsion arm's roller; the wishbone ears hang off its rear side and (on the
# left) the panhard ears hang off its front, ahead of the frame. The U-bolt bends sit in grooves in the
# saddle top so the arm clears them.
UB_HX, UB_HY = 2.625 * IN / 2.0, 3.0 * IN / 2.0       # U-bolt hole half spacing on the pad: across / along the spring
UB_R = 6.35                                           # 1/2" U-bolt
PAD_HALF_Y = 50.0                                     # fore-aft half depth of the axle's spring pad (front axle.FCStd)
PAD_Y0, PAD_Y1 = Y_FA - PAD_HALF_Y, Y_FA + PAD_HALF_Y
SADDLE_HX = 24.0                                      # saddle half width (X), between the U-bolt legs
GROOVE_HW, GROOVE_D = 7.0, 13.0                       # U-bolt grooves across the saddle top
BP_T, BP_HX, BP_HY = 9.5, 45.0, 48.0                  # plate under the beam
try:
    AX_BOT = _fa.common(Part.makeBox(8, 400, 1000, V(PERCH_X - 4.0, -200, -500))).BoundBox.ZMin   # flat underside at the pad centre
except Exception:
    AX_BOT = -205.0
wb_ear = WB_HEIM_HALF + TP / 2.0                     # wishbone ear centres either side of the heim
riser_hx = wb_ear + TP / 2.0                          # riser half width = outer face of the ear pair
for sk, s in SIDES.items():
    nm = NAME[sk]
    xp = s * PERCH_X
    key = 'perchbk_' + sk
    saddle = boxr(*sorted((xp - SADDLE_HX, xp + SADDLE_HX)), PAD_Y0, PAD_Y1, AX_FLAT_TOP, SADDLE_TOP)
    for dy in (-UB_HY, UB_HY):
        saddle = saddle.cut(boxr(xp - SADDLE_HX - 1.0, xp + SADDLE_HX + 1.0, Y_FA + dy - GROOVE_HW, Y_FA + dy + GROOVE_HW,
                                 SADDLE_TOP - GROOVE_D, SADDLE_TOP + 1.0))
    parts = [saddle]
    parts.append(boxr(xp - riser_hx, xp + riser_hx, PAD_Y1, PAD_Y1 + TP,
                      WB_AX_Z - 22.0, WB_AX_Z + 22.0))                          # riser behind the pad for the wishbone heim
    for dx in (-wb_ear, wb_ear):
        parts.append(boxr(xp + dx - TP / 2.0, xp + dx + TP / 2.0,
                          PAD_Y1 + TP, WB_AX_Y + 18.0, WB_AX_Z - 16.0, WB_AX_Z + 16.0))
    if sk == 'L':
        # short mount on the back of the pad, below the wishbone, so the bar stays ahead of the rails
        spx0 = xp + PAN_HEIM_R + 1.0
        spx1 = spx0 + TP
        parts.append(boxr(xp - riser_hx, xp + riser_hx, PAD_Y1, PAD_Y1 + TP, PAN_Z - 14.0, WB_AX_Z - 6.0))
        parts.append(boxr(spx0, spx1, PAD_Y1, pan_ax_y + ear_out + 2.0, PAN_Z - 14.0, PAN_Z + 14.0))
        for d in (-ear_dy, ear_dy):
            parts.append(boxr(xp - 16.0, spx1, pan_ax_y + d - TP / 2.0, pan_ax_y + d + TP / 2.0,
                              PAN_Z - 16.0, PAN_Z + 16.0))
    shp = fuse_all(parts)
    if _fa is not None:
        shp = shp.cut(_fa)
    add(key, shp, 'Axle bracket on the spring pad - ' + nm, 'Front suspension', RED)
    drill(key, V(xp, WB_AX_Y, WB_AX_Z), EX, PIN_R, 120)
    if sk == 'L':
        drill(key, V(pan_xa, pan_ax_y, PAN_Z), EY, PAN_BOLT_R, 60)
    add('wbaxpin_' + sk, cylc(V(xp, WB_AX_Y, WB_AX_Z), EX, PIN_R, 2 * (wb_ear + TP / 2.0) + 4.0),
        'Wishbone axle pin - ' + nm, 'Front suspension', STEEL)

    # plate under the beam and the two U-bolts (legs through the pad's holes, bends in the saddle grooves)
    bp_bot = AX_BOT - BP_T
    plt = boxr(xp - BP_HX, xp + BP_HX, Y_FA - BP_HY, Y_FA + BP_HY, bp_bot, AX_BOT)
    if _fa is not None:
        plt = plt.cut(_fa)                                                        # pocketed where the beam dips toward the centre
    add('axplate_' + sk, plt, 'U-bolt plate under the axle - ' + nm, 'Front suspension', RED)
    ub = []
    zc = SADDLE_TOP - UB_R
    for dy in (-UB_HY, UB_HY):
        ub.append(cyl2(V(xp - UB_HX, Y_FA + dy, zc), V(xp + UB_HX, Y_FA + dy, zc), UB_R))             # bend
        for dx in (-UB_HX, UB_HX):
            ub.append(cyl2(V(xp + dx, Y_FA + dy, zc), V(xp + dx, Y_FA + dy, bp_bot - 22.0), UB_R))    # leg
            ub.append(Part.makeCylinder(11.0, 10.0, V(xp + dx, Y_FA + dy, bp_bot - 10.0), EZ))         # nut
            drill('axplate_' + sk, V(xp + dx, Y_FA + dy, bp_bot + BP_T / 2.0), EZ, UB_R + 0.4, 30)
    add('axubolts_' + sk, Part.makeCompound(ub), 'Axle U-bolts - ' + nm, 'Front suspension', STEEL)

# panhard bolts: the link pins, and two bolts through the front plate into the crossmember web
pan_bolts = []
for px in (pan_xa, pan_xf):
    y0 = pan_ax_y - ear_out - 4.0
    pan_bolts.append(Part.makeCylinder(PAN_BOLT_R, 2 * ear_out + 8.0, V(px, y0, PAN_Z), EY))
    pan_bolts.append(Part.makeCylinder(9.5, 4.0, V(px, y0, PAN_Z), EY))
    pan_bolts.append(Part.makeCylinder(9.0, 4.0, V(px, pan_ax_y + ear_out, PAN_Z), EY))
for dx in (-14.0, 14.0):
    pan_bolts.append(Part.makeCylinder(4.0, TP + CM_TW + 2.0, V(dx, y_web - TP - 1.0, cm_bot + CM_TF / 2.0), EY))
add('panpins', Part.makeCompound(pan_bolts), 'Panhard bolts', 'Front suspension', STEEL)

# --------------------------------------------------------------------------
# center-mounted steering box. It bolts to the front face of the front crossmember. The sector
# shaft is fore-aft. The pitman arm is not drawn; nothing is connected to the shaft yet.
# --------------------------------------------------------------------------
CM_WEB_Y0 = CM_YS[0] - CM_TW / 2.0                     # front face of the front crossmember web
PIT_SHAFT_Z = Z_F - 16.0                                # follows the crossmember down with the front rails
PIT_T = 12.0                                           # sector-shaft boss thickness, along Y
PIT_Y = 30.0                                           # shaft ends behind the axle beam (clear of Y = 0)

box_y0 = PIT_Y + PIT_T / 2.0 + 2.0
steer = [boxr(-40.0, 40.0, box_y0, CM_WEB_Y0, Z_F - 26.0, Z_F + 32.0),                    # box
         boxr(-56.0, 56.0, CM_WEB_Y0 - TP, CM_WEB_Y0, Z_F - 30.0, Z_F + 30.0),            # flange on the web
         cylc(V(0.0, (box_y0 + CM_WEB_Y0) / 2.0, Z_F + 32.0), EZ, 9.0, 28.0)]            # column stub
steer.append(Part.makeCylinder(12.7, CM_WEB_Y0 - (PIT_Y - PIT_T / 2.0 - 4.0),
                               V(0.0, PIT_Y - PIT_T / 2.0 - 4.0, PIT_SHAFT_Z), EY))       # sector shaft
add('steerbox', fuse_all(steer), 'Steering box (center, on the front crossmember)', 'Steering', RED)
for dx in (-32.0, 32.0):
    for dz in (Z_F - 12.0, Z_F + 14.0):
        bolt_c = V(dx, CM_WEB_Y0 - TP / 2.0, dz)
        drill('steerbox', bolt_c, EY, 4.2, TP + CM_TW + 6.0)
        drill('cm1', bolt_c, EY, 4.2, TP + CM_TW + 6.0)
add('steerbolts', Part.makeCompound([
    Part.makeCylinder(4.0, TP + CM_TW + 4.0, V(dx, CM_WEB_Y0 - TP - 2.0, dz), EY)
    for dx in (-32.0, 32.0) for dz in (Z_F - 12.0, Z_F + 14.0)]),
    'Steering box bolts', 'Steering', STEEL)

# --------------------------------------------------------------------------
# finalize: drill rivet / pin holes, build the document, save
# --------------------------------------------------------------------------
for k, h in HOLES.items():
    PARTS[k]['shape'] = PARTS[k]['shape'].cut(Part.makeCompound(h))
for g, shapes in RIVETS.items():
    add('rivets_' + g, Part.makeCompound(shapes), g, 'Rivets', (0.12, 0.12, 0.12))

if 'IH_frame' in FreeCAD.listDocuments():
    FreeCAD.closeDocument('IH_frame')
doc = FreeCAD.newDocument('IH_frame')
frame_part = doc.addObject('App::Part', 'IH_Frame')
frame_part.Label = 'IH Frame'
frame_part.Visibility = True
grp_objs = {}
for g in GROUP_ORDER:
    go = doc.addObject('App::DocumentObjectGroup', 'G_' + ''.join(c if c.isalnum() else '_' for c in g))
    go.Label = g
    frame_part.addObject(go)
    go.Visibility = True
    grp_objs[g] = go
for key, p in PARTS.items():
    o = doc.addObject('Part::Feature', 'P_' + key)
    o.Shape = p['shape']
    o.Label = p['label']
    o.Visibility = True
    grp_objs[p['group']].addObject(o)
    try:
        if p['rgb'] and o.ViewObject is not None:
            o.ViewObject.ShapeColor = p['rgb']
    except Exception:
        pass
doc.recompute()
import time
for _try in range(60):                      # the project folder is occasionally unreachable for a few seconds
    try:
        doc.saveAs(OUT_PATH)
        break
    except Exception as _e:
        _last_err = _e
        time.sleep(0.5)
else:
    raise _last_err

def _check(shape):
    if shape.isNull():
        return 'NULL'
    return {'valid': shape.isValid(), 'solids': len(shape.Solids), 'vol_cm3': round(shape.Volume / 1000.0, 1)}

_report = {k: _check(p['shape']) for k, p in PARTS.items()}
_problems = {k: v for k, v in _report.items() if v == 'NULL' or not v['valid'] or v['solids'] == 0}
_result_ = {'parts': len(PARTS), 'rivets': {g: len(v) // 3 for g, v in RIVETS.items()},
            'problems': _problems,
            'rails': {k: _report[k] for k in ('rail_L', 'rail_R')},
            'spring_eye_Y': [round(Y_EYE_F, 1), round(Y_EYE_R, 1)], 'eye_Z': round(EYE_Z, 1),
            'Y_FA': round(Y_FA, 1), 'FA_Y': [round(FA_Y0, 1), round(FA_Y1, 1)],
            'wishbone': {'axle': [round(PERCH_X, 1), round(WB_AX_Y, 1), round(WB_AX_Z, 1)],
                         'frame': [round(WB_FR_X, 1), round(WB_FR_Y, 1), round(WB_FR_Z, 1)],
                         'slope_deg': round(math.degrees(math.atan2(WB_FR_Z - WB_AX_Z, WB_FR_Y - WB_AX_Y)), 2)},
            'Z_F': round(Z_F, 1),
            'arm_slope_deg': {sk: round(math.degrees(math.atan2(BAR_ZS[sk] - zr, BAR_Y[sk] - yr)), 2) for sk in SIDES}}

print(_result_)
