"""Board artwork as silkscreen (black ink on the white solder mask).

portrait(): hardware/art/portrait.png (black drawing on a transparent background) becomes filled
silkscreen polygons with smooth outlines:
  1. The drawing is resampled to RES (0.01 mm per pixel at board size).
  2. JLC prints silkscreen lines and gaps down to about 0.153 mm, and many of the drawing's strokes are
     ~0.1 mm at this size. ink_field() finds the strokes and gaps narrower than MINW and lowers or
     raises the threshold smoothly around them, so they widen evenly and nothing else moves.
  3. The field is traced at the half level (marching squares) and thinned with Ramer-Douglas-Peucker
     to TOL, giving clean curved outlines; islands and holes under SPECK square are dropped.
On the back the art is mirrored so it reads correctly when the board is turned over. It keeps CLR clear
of every pad (JLC would clip it there anyway), stays out of every part's courtyard, and off the board edge.

label(): silkscreen text (mirrored on the back), scaled down if it would run past its slot.
"""
import os
import numpy as np
import pcbnew
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', 'art', 'portrait.png')
MINW = 0.16      # mm, smallest printed line or gap (JLC silkscreen minimum 0.153 mm)
EDGE = 0.035     # mm, edge blur: smooths the brush jitter and sets how far edges can shift
SPREAD = 0.06    # mm, how far a thin-stroke find spreads along and around its line
SHIFT = 0.3      # threshold swing: about +0.03 mm on each side of a thin stroke or gap
SPECK = 0.12     # mm, islands and holes smaller than this square are dropped
TOL = 0.004      # mm, outline simplification tolerance
RES = 0.01       # mm per pixel
CLR = 0.25       # mm, art kept off pads
mm = pcbnew.FromMM


# ---------------- raster clean-up (round structuring elements through FFT convolution)
def _conv(m, ker):
    H, W = m.shape
    kh, kw = ker.shape
    sh = (H + kh, W + kw)
    out = np.fft.irfft2(np.fft.rfft2(m, sh) * np.fft.rfft2(ker, sh), sh)
    return out[kh // 2:kh // 2 + H, kw // 2:kw // 2 + W]


def _disk(r):
    n = int(np.ceil(r))
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    return (x * x + y * y <= r * r + 1e-9).astype(float)


def _dil(m, r):
    return _conv(m.astype(float), _disk(r)) > 0.5


def _ero(m, r):
    d = _disk(r)
    return _conv(m.astype(float), d) > d.sum() - 0.5


def _open(m, r):
    return _dil(_ero(m, r), r)


def _close(m, r):
    return ~_open(~m, r)


def _gauss(m, s):
    n = int(np.ceil(3 * s))
    x = np.arange(-n, n + 1)
    g = np.exp(-x * x / (2 * s * s))
    k = np.outer(g, g)
    return _conv(m.astype(float), k / k.sum())


def ink_field(size):
    """Smooth field at RES, traced at 0.5 (above = ink).

    Strokes and gaps narrower than MINW are found with a round opening of the lightly smoothed
    drawing. Those finds are spread into smooth weights (Wb for thin black, Ww for thin white), and the
    drawing, blurred by EDGE, is thresholded at 0.5 - SHIFT * (Wb - Ww): thin black lines get a lower
    threshold and print bolder, thin white lines a higher one and open up, and everything else keeps
    its edge. Because the threshold changes smoothly, a line is widened evenly along its length
    instead of in lumps. Where thin black and thin white lines touch (the earphone cable) the two
    cancel and the drawing is left as it is."""
    im = Image.open(ART)
    a = im.getchannel('A') if 'A' in im.getbands() else im.convert('L').point(lambda v: 255 - v)
    n = int(round(size / RES))
    a = np.pad(np.asarray(a.resize((n, n), Image.LANCZOS), float) / 255, 16)
    b = _gauss(a, 0.015 / RES) > 0.5
    r = MINW / 2 / RES
    thin_b = b & ~_open(b, r)
    thin_w = ~b & ~_open(~b, r)
    Wb = np.clip(_gauss(thin_b, SPREAD / RES) / 0.2, 0, 1)
    Ww = np.clip(_gauss(thin_w, SPREAD / RES) / 0.2, 0, 1)
    return _gauss(a, EDGE / RES) + SHIFT * (Wb - Ww)


# ---------------- contour tracing
def _rdp(P, tol):
    """Ramer-Douglas-Peucker on an open polyline (N x 2), iterative."""
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        a, b = P[i], P[j]
        d = b - a; L = np.hypot(*d)
        seg = P[i + 1:j] - a
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L if L > 0 else np.hypot(seg[:, 0], seg[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k; keep[m] = True
            st += [(i, m), (m, j)]
    return P[keep]


def contours(F, lev=0.5):
    """Closed outlines of F > lev as (x=col, y=row) float arrays, ink kept on the left of travel."""
    H, W = F.shape
    tl, tr, br, bl = F[:-1, :-1], F[:-1, 1:], F[1:, 1:], F[1:, :-1]
    case = (tl > lev) * 8 + (tr > lev) * 4 + (br > lev) * 2 + (bl > lev) * 1
    ctr = (tl + tr + br + bl) / 4 > lev
    # edge ids: T = H(i,j), B = H(i+1,j), L = V(i,j), R = V(i,j+1)
    NH = H * W
    I, J = np.nonzero((case > 0) & (case < 15))
    c, cin = case[I, J], ctr[I, J]
    eid = {'T': I * W + J, 'B': (I + 1) * W + J, 'L': NH + I * W + J, 'R': NH + I * W + J + 1}
    table = {1: ['LB'], 2: ['BR'], 3: ['LR'], 4: ['TR'], 6: ['TB'], 7: ['TL'], 8: ['LT'], 9: ['TB'],
             11: ['TR'], 12: ['LR'], 13: ['RB'], 14: ['LB']}
    segs = []
    for cs, pairs in table.items():
        sel = c == cs
        for p in pairs:
            segs.append(np.stack([eid[p[0]][sel], eid[p[1]][sel]], 1))
    for cs, yes, no in ((5, ['LT', 'RB'], ['TR', 'LB']), (10, ['TR', 'LB'], ['LT', 'RB'])):
        for flag, pairs in ((True, yes), (False, no)):
            sel = (c == cs) & (cin == flag)
            for p in pairs:
                segs.append(np.stack([eid[p[0]][sel], eid[p[1]][sel]], 1))
    S = np.concatenate(segs)

    def pt(e):
        if e < NH:
            i, j = divmod(e, W); a, b = F[i, j], F[i, j + 1]
            return (j + (lev - a) / (b - a), i)
        i, j = divmod(e - NH, W); a, b = F[i, j], F[i + 1, j]
        return (j, i + (lev - a) / (b - a))
    nb = {}
    for a, b in S.tolist():
        nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in list(nb):
        if start in seen:
            continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [q for q in nb[cur] if q != prev]
            if not nxt:
                break
            q = nxt[0] if nxt[0] not in seen or nxt[0] == start else (nxt[1] if len(nxt) > 1 else nxt[0])
            if q == start:
                break
            if q in seen:
                break
            seen.add(q); loop.append(q); prev, cur = cur, q
        if len(loop) < 4:
            continue
        P = np.array([pt(e) for e in loop])
        # orient: ink on the left of travel (image y runs down, so "left" is +normal (dy, -dx))
        # (vote over several points 2 px off the line, so rounding can't land on the wrong side)
        votes = 0
        for t in range(0, len(P) - 1, max(1, (len(P) - 1) // 9)):
            d = P[t + 1] - P[t]; m = (P[t] + P[t + 1]) / 2
            nrm = np.array([d[1], -d[0]]) / (np.hypot(*d) or 1)
            q = m + 2.0 * nrm
            qi, qj = int(np.clip(round(q[1]), 0, H - 1)), int(np.clip(round(q[0]), 0, W - 1))
            votes += 1 if F[qi, qj] > lev else -1
        if votes < 0:
            P = P[::-1]
        loops.append(P)
    return loops


def _poly_rect(k, x0, y0, x1, y1):
    sp = pcbnew.SHAPE_POLY_SET()
    sp.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        p = k.K(x, y)
        sp.Append(p.x, p.y)
    return sp


def _keepouts(k, side):
    """Pads (+CLR), part courtyards and vias on one side: the art never runs under a part."""
    cu, mask, cy = ((pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_CrtYd) if side == 'F'
                    else (pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_CrtYd))
    ko = pcbnew.SHAPE_POLY_SET()
    for f in k.b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(cu) or p.IsOnLayer(mask):
                p.TransformShapeToPolygon(ko, mask, mm(CLR), mm(0.005), pcbnew.ERROR_INSIDE)
        c = f.GetCourtyard(cy)
        for i in range(c.OutlineCount()):
            ko.AddOutline(c.Outline(i))
    for t in k.b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            c = t.GetPosition(); r = t.GetWidth(pcbnew.F_Cu) // 2 + mm(CLR)
            ko.NewOutline()
            for i in range(24):
                a = 2 * np.pi * i / 24
                ko.Append(int(c.x + r * np.cos(a)), int(c.y + r * np.sin(a)))
    ko.Simplify()
    return ko


def _add_poly(k, sp, layer):
    sp.Simplify()
    sp.Fracture()
    n = 0
    for i in range(sp.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(sp.Outline(i))
        s = pcbnew.PCB_SHAPE(k.b)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(one)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(layer)
        k.b.Add(s)
        n += 1
    return n


def portrait(k, cx, cy, size, side='F', rot=0, edge=0.4):
    """Place the drawing, `size` mm square, centred at (cx, cy) on that side's silkscreen.
    rot turns the picture counter-clockwise as seen from that side (90: the picture's top points to -x,
    so it stands upright when the board is held with the jack end on the left)."""
    F = ink_field(size)
    n = F.shape[0]
    th = np.radians(rot)
    ct, st = np.cos(th), np.sin(th)
    sx = -1 if side == 'B' else 1                       # seen from the back, x runs the other way
    loops = []
    for P in contours(F):
        Q = np.vstack([P, P[:1]])
        Q = _rdp(Q, TOL / RES)[:-1]
        if len(Q) < 3:
            continue
        # signed area in image coordinates: contours() keeps ink on the left, so with rows running
        # down an ink outline comes out negative and a white hole positive
        sa = 0.5 * (np.dot(Q[:, 0], np.roll(Q[:, 1], -1)) - np.dot(Q[:, 1], np.roll(Q[:, 0], -1))) * RES * RES
        if abs(sa) < SPECK * SPECK:
            continue
        u = (Q[:, 0] - n / 2) * RES                     # picture right
        v = (n / 2 - Q[:, 1]) * RES                     # picture up
        x, y = u * ct - v * st, u * st + v * ct
        one = pcbnew.SHAPE_POLY_SET()
        one.NewOutline()
        for xi, yi in zip(x, y):
            p = k.K(float(cx + sx * xi), float(cy + yi))
            one.Append(p.x, p.y)
        loops.append((abs(sa), sa < 0, one))
    # largest first: every loop sits inside a bigger one, so add ink outlines and cut white holes in turn
    art = pcbnew.SHAPE_POLY_SET()
    for _, ink, one in sorted(loops, key=lambda t: -t[0]):
        if ink:
            art.BooleanAdd(one)
        else:
            art.BooleanSubtract(one)
    x0, x1, y0, y1 = k.outline
    art.BooleanIntersection(_poly_rect(k, x0 + edge, y0 + edge, x1 - edge, y1 - edge))
    art.BooleanSubtract(_keepouts(k, side))
    return _add_poly(k, art, pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS)


def label(k, s, x, y, size, length, side='F', angle=90, thick=0.17):
    """Silkscreen text centred at (x, y), mirrored on the back; shrinks to fit `length` mm along its run."""
    for _ in range(8):
        t = pcbnew.PCB_TEXT(k.b)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(thick))
        t.SetMirrored(side == 'B')
        t.SetTextAngleDegrees(angle)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(k.K(x, y))
        bb = t.GetBoundingBox()
        run = pcbnew.ToMM(max(bb.GetWidth(), bb.GetHeight()))
        if run <= length:
            k.b.Add(t)
            return size, run
        size *= length / run * 0.98
    raise RuntimeError(f'label {s!r} does not fit in {length} mm')
