"""Small helpers around pcbnew for a scripted, hand-routed board.

Coordinates in the scripts are CASE coordinates in mm (as in case-model/index.html):
  x across the stick (-11 .. 11 on the main board, + = right side wall with USB-C and microSD)
  y along the stick from the bottom end (jack end) upward.
They map to KiCad as  X = OX + 11 + x,  Y = OY + 92 - y.  The front (display side) is F.Cu.
"""
import os, sys, math
import pcbnew

KI = r'C:/Program Files/KiCad/10.0/share/kicad/footprints'
HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.abspath(os.path.join(HERE, '..'))
OX, OY = 100.0, 100.0
mm = pcbnew.FromMM

LAYER = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'In1': pcbnew.In1_Cu, 'In2': pcbnew.In2_Cu}


class Kit:
    def __init__(self, x0=-11, x1=11, y0=1.7, y1=92.0, ox=OX, oy=OY, ytop=92.0):
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(4)
        self.ox, self.oy, self.ytop = ox, oy, ytop
        self.fps, self.nets = {}, {}
        self.outline = (x0, x1, y0, y1)

    # ---------------- coordinates
    def K(self, x, y):
        return pcbnew.VECTOR2I(mm(self.ox + 11 + x), mm(self.oy + self.ytop - y))

    def C(self, v):
        return (round(pcbnew.ToMM(v.x) - self.ox - 11, 4), round(self.ytop - (pcbnew.ToMM(v.y) - self.oy), 4))

    # ---------------- nets
    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(n)
            self.nets[name] = n
        return self.nets[name]

    # ---------------- footprints
    def load(self, fpid):
        lib, name = fpid.split(':')
        path = os.path.join(HW, 'lib', 'SolaceMini.pretty') if lib == 'SolaceMini' else os.path.join(KI, lib + '.pretty')
        f = pcbnew.FootprintLoad(path, name)
        assert f is not None, fpid
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        return f

    links = {}
    nc = {}

    def load_netlist(self, path):
        """ref -> symbol path and sheet fields, read from the KiCad netlist."""
        import re
        t = open(path, encoding='utf-8').read()
        for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\(tstamps "([0-9a-f-]+)"\)\s*\(units', t, re.S):
            ref, body, uid = m.group(1), m.group(2), m.group(3)
            sp = re.search(r'\(sheetpath\s+\(names "[^"]*"\)\s+\(tstamps "([^"]*)"\)', body).group(1)
            fl = dict(re.findall(r'\(property\s+\(name "(Sheetname|Sheetfile)"\)\s+\(value "([^"]*)"\)', body))
            self.links[ref] = {'path': sp + uid, **fl}
        # schematic no-connect pins get their own 'unconnected-(...)' nets; give the pads the same names
        for m in re.finditer(r'\(net\s+\(code "\d+"\)\s+\(name "(unconnected-[^"]*)"\)(.*?)\n\t\t\)', t, re.S):
            for r_, p_ in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2)):
                self.nc[(r_, p_)] = m.group(1)

    def place(self, part, x, y, rot=0, side='F'):
        f = self.load(part.fp)
        self.b.Add(f)
        f.SetReference(part.ref)
        f.SetValue(part.value)
        f.SetPosition(self.K(x, y))
        if side == 'B':
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot)
        for fld, val in (('LCSC', part.lcsc), ('MPN', part.mpn)):
            f.SetField(fld, val or '')
            f.GetField(fld).SetVisible(False)
        link = self.links.get(part.ref)
        if link:   # tie the footprint to its schematic symbol (schematic parity)
            f.SetPath(pcbnew.KIID_PATH(link['path']))
            for fld in ('Sheetname', 'Sheetfile'):
                f.SetField(fld, link[fld]); f.GetField(fld).SetVisible(False)
        # library silkscreen is dropped (dense board, JLC needs none); references go on the fab layer
        r = f.Reference()
        for it in list(f.GraphicalItems()):
            if it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                it.SetLayer(pcbnew.F_Fab if it.GetLayer() == pcbnew.F_SilkS else pcbnew.B_Fab)
        r.SetLayer(pcbnew.F_Fab if side == 'F' else pcbnew.B_Fab)
        r.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
        r.SetTextThickness(mm(0.08))
        r.SetPosition(f.GetPosition())
        r.SetMirrored(side == 'B')
        f.Value().SetVisible(False)
        # our own 3D model, for custom footprints and stock ones whose model KiCad doesn't install
        name = part.fp.split(':')[1]
        if os.path.exists(os.path.join(HW, 'lib', 'SolaceMini.3dshapes', name + '.wrl')):
            f.Models().clear()
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = '${KIPRJMOD}/../lib/SolaceMini.3dshapes/' + name + '.wrl'
            f.Models().push_back(m)
        f.SetDNP(not part.fitted)
        f.SetExcludedFromBOM(not part.fitted)
        f.SetExcludedFromPosFiles(not part.fitted)
        for pad in f.Pads():
            n = pad.GetNumber()
            if n in part.conn and part.conn[n]:
                pad.SetNet(self.net(part.conn[n]))
            elif (part.ref, n) in self.nc:
                pad.SetNet(self.net(self.nc[(part.ref, n)]))
        self.fps[part.ref] = f
        return f

    def pad(self, ref, num, which=0):
        ps = [p for p in self.fps[ref].Pads() if p.GetNumber() == num]
        assert ps, (ref, num)
        return self.C(ps[which].GetPosition())

    # ---------------- copper
    def track(self, net, layer, width, pts):
        pts = [p if isinstance(p, tuple) else p for p in pts]
        for a, c in zip(pts, pts[1:]):
            if a == c:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(self.K(*a))
            t.SetEnd(self.K(*c))
            t.SetWidth(mm(width))
            t.SetLayer(LAYER[layer])
            t.SetNet(self.net(net))
            self.b.Add(t)

    def via(self, net, x, y, size=0.5, drill=0.25):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(self.K(x, y))
        v.SetWidth(mm(size))
        v.SetDrill(mm(drill))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.net(net))
        self.b.Add(v)
        return v

    def zone(self, net, layer, poly, priority=0, clearance=0.2, minw=0.15, thermal=True, name=None):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(LAYER[layer])
        if net:
            z.SetNet(self.net(net))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(self.K(x, y))
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(minw))
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        if name:
            z.SetZoneName(name)
        self.b.Add(z)
        return z

    def keepout(self, layers, poly, tracks=True, vias=True, pads=False, pours=True):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(LAYER[l])
        z.SetLayerSet(ls)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(self.K(x, y))
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowPads(pads)
        z.SetDoNotAllowZoneFills(pours)
        z.SetDoNotAllowFootprints(False)
        self.b.Add(z)

    # ---------------- graphics
    def line(self, layer, a, c, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.K(*a))
        s.SetEnd(self.K(*c))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        self.b.Add(s)

    def arc(self, layer, start, mid, end, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(self.K(*start), self.K(*mid), self.K(*end))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        self.b.Add(s)

    def text(self, layer, s, x, y, size=0.8, mirror=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(self.K(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * 0.15))
        t.SetMirrored(mirror)
        self.b.Add(t)

    def rounded_outline(self, r=0.8):
        x0, x1, y0, y1 = self.outline
        E = pcbnew.Edge_Cuts
        self.line(E, (x0 + r, y0), (x1 - r, y0))
        self.line(E, (x1, y0 + r), (x1, y1 - r))
        self.line(E, (x1 - r, y1), (x0 + r, y1))
        self.line(E, (x0, y1 - r), (x0, y0 + r))
        k = r * (1 - math.sqrt(0.5))
        self.arc(E, (x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r))
        self.arc(E, (x1, y1 - r), (x1 - k, y1 - k), (x1 - r, y1))
        self.arc(E, (x0 + r, y1), (x0 + k, y1 - k), (x0, y1 - r))
        self.arc(E, (x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0))

    # ---------------- rules / stackup
    def rules(self):
        ds = self.b.GetDesignSettings()
        ds.m_TrackMinWidth = mm(0.1)
        ds.m_ViasMinSize = mm(0.45)
        ds.m_MinThroughDrill = mm(0.2)
        ds.m_MinClearance = mm(0.1)
        ds.m_CopperEdgeClearance = mm(0.25)
        ds.m_HoleClearance = mm(0.2)
        ds.m_HoleToHoleMin = mm(0.25)
        ds.m_SilkClearance = mm(0.0)
        ds.SetBoardThickness(mm(1.6))
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(mm(0.1))
        nc.SetTrackWidth(mm(0.127))
        nc.SetViaDiameter(mm(0.5))
        nc.SetViaDrill(mm(0.25))

    def fill(self):
        self.b.BuildConnectivity()
        f = pcbnew.ZONE_FILLER(self.b)
        f.Fill(self.b.Zones())
        self.b.BuildConnectivity()

    def save(self, path, mask='White', silk='Black'):
        self.b.Save(path)
        add_stackup(path, self.b.GetCopperLayerCount(), mask, silk)


def add_stackup(path, layers, mask='White', silk='Black'):
    """Write the physical stack-up into the board's setup section (SWIG can't reach it in KiCad 10).
    4 layers = JLC04161H-7628; 2 layers = 1.6 mm FR4.  Colours are what the 3D viewer and renders show;
    the real colour is chosen on JLC's order form (white mask always comes with black silkscreen)."""
    with open(path, encoding='utf-8') as f:
        s = f.read()
    if '(stackup' in s:
        return
    L = ['(layer "F.SilkS" (type "Top Silk Screen") (color "%s"))' % silk,
         '(layer "F.Paste" (type "Top Solder Paste"))',
         '(layer "F.Mask" (type "Top Solder Mask") (color "%s") (thickness 0.01))' % mask,
         '(layer "F.Cu" (type "copper") (thickness 0.035))']
    pp = '(type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))'
    if layers == 4:
        L += ['(layer "dielectric 1" ' + pp,
              '(layer "In1.Cu" (type "copper") (thickness 0.0152))',
              '(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))',
              '(layer "In2.Cu" (type "copper") (thickness 0.0152))',
              '(layer "dielectric 3" ' + pp]
    else:
        L += ['(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))']
    L += ['(layer "B.Cu" (type "copper") (thickness 0.035))',
          '(layer "B.Mask" (type "Bottom Solder Mask") (color "%s") (thickness 0.01))' % mask,
          '(layer "B.Paste" (type "Bottom Solder Paste"))',
          '(layer "B.SilkS" (type "Bottom Silk Screen") (color "%s"))' % silk,
          '(copper_finish "ENIG")', '(dielectric_constraints no)']
    block = '(stackup\n\t\t\t' + '\n\t\t\t'.join(L) + '\n\t\t)\n\t\t'
    i = s.index('(setup') + len('(setup')
    j = s.index('(', i)
    s = s[:j] + block + s[j:]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s)


def dump(k, path):
    """Write geometry for plot.py: pads, courtyards, tracks, vias (case coordinates)."""
    import json
    out = {'pads': [], 'fps': [], 'tracks': [], 'vias': [], 'outline': k.outline}
    for ref, f in k.fps.items():
        side = 'B' if f.GetLayer() == pcbnew.B_Cu else 'F'
        bb = None
        cy = f.GetCourtyard(pcbnew.B_CrtYd if side == 'B' else pcbnew.F_CrtYd)
        if cy.OutlineCount():
            b2 = cy.BBox()
            bb = [k.C(pcbnew.VECTOR2I(b2.GetLeft(), b2.GetBottom())), k.C(pcbnew.VECTOR2I(b2.GetRight(), b2.GetTop()))]
        else:   # no courtyard (test pads, net ties): pad extent + 0.15
            xs = []; ys = []
            for p in f.Pads():
                bbp = p.GetBoundingBox()
                for v in (pcbnew.VECTOR2I(bbp.GetLeft(), bbp.GetBottom()), pcbnew.VECTOR2I(bbp.GetRight(), bbp.GetTop())):
                    c = k.C(v); xs.append(c[0]); ys.append(c[1])
            if xs:
                bb = [[min(xs) - 0.15, min(ys) - 0.15], [max(xs) + 0.15, max(ys) + 0.15]]
        out['fps'].append({'ref': ref, 'side': side, 'pos': k.C(f.GetPosition()), 'cy': bb})
        for p in f.Pads():
            bbp = p.GetBoundingBox()
            a = k.C(pcbnew.VECTOR2I(bbp.GetLeft(), bbp.GetBottom()))
            c = k.C(pcbnew.VECTOR2I(bbp.GetRight(), bbp.GetTop()))
            th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            out['pads'].append({'ref': ref, 'num': p.GetNumber(), 'net': p.GetNetname(), 'side': 'T' if th else side,
                                'bb': [a, c], 'pos': k.C(p.GetPosition()), 'npth': p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH})
    for t in k.b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            out['vias'].append({'net': t.GetNetname(), 'pos': k.C(t.GetPosition()), 'd': pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))})
        else:
            out['tracks'].append({'net': t.GetNetname(), 'layer': t.GetLayerName(), 'a': k.C(t.GetStart()), 'b': k.C(t.GetEnd()),
                                  'w': pcbnew.ToMM(t.GetWidth())})
    json.dump(out, open(path, 'w'))
