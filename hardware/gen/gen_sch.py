"""Generate the KiCad schematics from design.py.

main board : hardware/main/solace_main.kicad_sch (root) + power/mcu/audio/io sheets
end-cap    : hardware/endcap/solace_endcap.kicad_sch

Each pin gets a short wire stub and a global label carrying its net name, so the
connectivity is exactly the netlist in design.py. Unused pins get a no-connect flag.
"""
import os, uuid, math, sys
sys.path.insert(0, os.path.dirname(__file__))
import design as D

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
G = 2.54
TYPES = {'pi': 'power_in', 'po': 'power_out', 'p': 'passive', 'b': 'bidirectional', 'i': 'input',
         'o': 'output', 'oc': 'open_collector', 't': 'tri_state', 'nc': 'no_connect'}
PASSIVE2 = {'R', 'C', 'L', 'FB', 'NETTIE', 'XTAL_2P'}
SHEETS = [('power', 'Power'), ('mcu', 'MCU and memory'), ('audio', 'Audio'), ('io', 'Storage, display and controls')]
PRJ = {'main': 'solace_main', 'endcap': 'solace_endcap'}


def U():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def eff(size=1.27, hide=False, justify=None):
    j = f' (justify {justify})' if justify else ''
    h = ' (hide yes)' if hide else ''
    return f'(effects (font (size {size} {size})){j}{h})'


# ---------------------------------------------------------------- symbol geometry
def sym_layout(part):
    """Return (pins_geom, body) for a symbol. pins_geom: list of (num, name, type, x, y, angle)."""
    pins = part.pins
    if part.sym in PASSIVE2 or (len(pins) == 2 and part.sym not in ('TP',)):
        g = [(pins[0][0], pins[0][1], pins[0][2], -3.81, 0, 0), (pins[1][0], pins[1][1], pins[1][2], 3.81, 0, 180)]
        return g, ('rect', -1.27, -0.762, 1.27, 0.762), True
    if len(pins) == 1:
        return [(pins[0][0], pins[0][1], pins[0][2], -2.54, 0, 0)], ('rect', -0.635, -0.635, 0.635, 0.635), True
    # IC: power pins first on the left, then the rest split
    order = sorted(pins, key=lambda p: (0 if p[2] in ('pi', 'po') else 1))
    n = len(order)
    nl = (n + 1) // 2
    left, right = order[:nl], order[nl:]
    longest = max(len(p[1]) for p in pins)
    w = max(10.16, math.ceil((longest * 1.27 * 0.8 * 2 + 2.54) / G) * G)
    h = max(len(left), len(right)) * G + G
    g = []
    for i, p in enumerate(left):
        g.append((p[0], p[1], p[2], -w / 2 - G, h / 2 - G - i * G, 0))
    for i, p in enumerate(right):
        g.append((p[0], p[1], p[2], w / 2 + G, h / 2 - G - i * G, 180))
    return g, ('rect', -w / 2, -h / 2, w / 2, h / 2), False


def lib_symbol(name, part):
    g, body, small = sym_layout(part)
    pin_names = '(pin_names (offset 0.254) (hide yes))' if small else '(pin_names (offset 0.508))'
    pin_nums = '(pin_numbers (hide yes))' if part.sym in ('R', 'C', 'L', 'FB', 'NETTIE') else ''
    out = [f'(symbol {q(D.LIB + ":" + name)} {pin_nums} {pin_names} (exclude_from_sim no) (in_bom {"no" if name=="PWR_FLAG" else "yes"}) (on_board {"no" if name=="PWR_FLAG" else "yes"})',
           f'  (property "Reference" {q(ref_prefix(part.ref))} (at 0 {round(body[4] + 1.27, 3)} 0) {eff()})',
           f'  (property "Value" {q(name)} (at 0 {round(body[2] - 1.27, 3)} 0) {eff()})',
           f'  (property "Footprint" "" (at 0 0 0) {eff(hide=True)})',
           f'  (property "Datasheet" "" (at 0 0 0) {eff(hide=True)})',
           f'  (symbol {q(name + "_0_1")} (rectangle (start {body[1]} {body[2]}) (end {body[3]} {body[4]}) (stroke (width 0.254) (type default)) (fill (type {"none" if small else "background"}))))',
           f'  (symbol {q(name + "_1_1")}']
    for num, pname, t, x, y, a in g:
        out.append(f'    (pin {TYPES[t]} line (at {round(x,3)} {round(y,3)} {a}) (length 2.54) (name {q(pname)} {eff()}) (number {q(num)} {eff()}))')
    out.append('  )')
    out.append(')')
    return '\n'.join(out)


def ref_prefix(ref):
    return ''.join(c for c in ref if not c.isdigit())


FLAG = D.Part('#FLG', 'PWR_FLAG', 'PWR_FLAG', [('1', 'pwr', 'po')], {'1': None}, '', '')


def flag_symbol():
    return (f'(symbol {q(D.LIB + ":PWR_FLAG")} (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom no) (on_board no)\n'
            f'  (property "Reference" "#FLG" (at 0 1.905 0) {eff(hide=True)})\n'
            f'  (property "Value" "PWR_FLAG" (at 0 3.81 0) {eff()})\n'
            f'  (property "Footprint" "" (at 0 0 0) {eff(hide=True)})\n'
            f'  (property "Datasheet" "" (at 0 0 0) {eff(hide=True)})\n'
            f'  (symbol "PWR_FLAG_0_0" (pin power_out line (at 0 0 90) (length 0) (name "pwr" {eff()}) (number "1" {eff()})))\n'
            f'  (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))\n'
            f')')


# ---------------------------------------------------------------- sheet builder
class Sheet:
    def __init__(self, project, root_uuid, sheet_uuid, title, page):
        self.items, self.syms = [], {}
        self.project, self.root_uuid, self.sheet_uuid = project, root_uuid, sheet_uuid
        self.title, self.page = title, page
        self.uuid = U() if sheet_uuid else root_uuid   # a child file has its own uuid
        self.flags = 0

    def path(self):
        return f'/{self.root_uuid}' + (f'/{self.sheet_uuid}' if self.sheet_uuid else '')

    def place(self, part, X, Y):
        name = part.sym
        if name not in self.syms:
            self.syms[name] = lib_symbol(name, part)
        g, body, small = sym_layout(part)
        props = [f'(property "Reference" {q(part.ref)} (at {X} {round(Y + body[2] - 1.5, 3)} 0) {eff()})',
                 f'(property "Value" {q(part.value)} (at {X} {round(Y - body[2] + 1.5, 3)} 0) {eff()})',
                 f'(property "Footprint" {q(part.fp)} (at {X} {Y} 0) {eff(hide=True)})',
                 f'(property "Datasheet" "" (at {X} {Y} 0) {eff(hide=True)})',
                 f'(property "LCSC" {q(part.lcsc)} (at {X} {Y} 0) {eff(hide=True)})',
                 f'(property "MPN" {q(part.mpn)} (at {X} {Y} 0) {eff(hide=True)})']
        dnp = 'no' if part.fitted else 'yes'
        inbom = 'yes' if part.fitted else 'no'
        pins = ' '.join(f'(pin {q(p[0])} (uuid {q(U())}))' for p in part.pins)
        self.items.append(
            f'(symbol (lib_id {q(D.LIB + ":" + name)}) (at {X} {Y} 0) (unit 1) (exclude_from_sim no) (in_bom {inbom}) (on_board yes) (dnp {dnp})\n'
            f'  (uuid {q(U())})\n  ' + '\n  '.join(props) + f'\n  {pins}\n'
            f'  (instances (project {q(self.project)} (path {q(self.path())} (reference {q(part.ref)}) (unit 1))))\n)')
        # wires + labels
        for num, pname, t, x, y, a in g:
            px, py = round(X + x, 3), round(Y - y, 3)
            net = part.conn[num]
            if net is None:
                self.items.append(f'(no_connect (at {px} {py}) (uuid {q(U())}))')
                continue
            dx = -G if a == 0 else G
            ex = round(px + dx, 3)
            self.items.append(f'(wire (pts (xy {px} {py}) (xy {ex} {py})) (stroke (width 0) (type default)) (uuid {q(U())}))')
            ang = 180 if a == 0 else 0
            just = 'right' if ang == 180 else 'left'
            self.items.append(f'(global_label {q(net)} (shape passive) (at {ex} {py} {ang}) (fields_autoplaced yes) {eff(justify=just)} (uuid {q(U())})\n'
                              f'  (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {py} 0) {eff(hide=True)}))')
        # note text under the part
        if part.note:
            self.text(part.note, X - (body[3] - body[1]) / 2 - 2 * G, round(Y - body[2] + 3.5, 3), size=1.0)
        return body

    def flag(self, net, X, Y):
        self.flags += 1
        self.syms['PWR_FLAG'] = flag_symbol()
        ref = f'#FLG{self.page}{self.flags:02d}'
        self.items.append(
            f'(symbol (lib_id {q(D.LIB + ":PWR_FLAG")}) (at {X} {Y} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no)\n'
            f'  (uuid {q(U())})\n  (property "Reference" {q(ref)} (at {X} {Y-3} 0) {eff(hide=True)})\n'
            f'  (property "Value" "PWR_FLAG" (at {X} {Y-4} 0) {eff()})\n  (property "Footprint" "" (at {X} {Y} 0) {eff(hide=True)})\n'
            f'  (property "Datasheet" "" (at {X} {Y} 0) {eff(hide=True)})\n  (pin "1" (uuid {q(U())}))\n'
            f'  (instances (project {q(self.project)} (path {q(self.path())} (reference {q(ref)}) (unit 1))))\n)')
        self.items.append(f'(wire (pts (xy {X} {Y}) (xy {X} {Y + G})) (stroke (width 0) (type default)) (uuid {q(U())}))')
        self.items.append(f'(global_label {q(net)} (shape passive) (at {X} {Y + G} 270) (fields_autoplaced yes) {eff(justify="right")} (uuid {q(U())})\n'
                          f'  (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {X} {Y} 0) {eff(hide=True)}))')

    def text(self, s, X, Y, size=1.27):
        s = s.replace('\n', '\\n')
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {round(X,3)} {round(Y,3)} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(U())}))')

    def render(self, paper='A2', extra=''):
        libs = '\n'.join(self.syms.values())
        return (f'(kicad_sch (version 20231120) (generator "solace_gen") (generator_version "8.0")\n'
                f'(uuid {q(self.uuid)})\n(paper {q(paper)})\n'
                f'(title_block (title {q("Solace Mini - " + self.title)}) (date "2026-12-12") (rev "0.1") (company "Solace Mini"))\n'
                f'(lib_symbols\n{libs}\n)\n' + '\n'.join(self.items) + '\n' + extra + ')\n')


def layout_parts(sheet, parts, x0=20, y0=30, maxw=560, maxh=400):
    """Shelf packing, row by row."""
    x, y, rowh = x0, y0, 0
    for p in parts:
        g, body, small = sym_layout(p)
        w = (body[3] - body[1]) + 2 * G * 2 + 2 * 26   # body + stubs + labels both sides
        h = (body[4] - body[2]) + 14 + (6 if p.note else 0)
        if x + w > maxw:
            x, y, rowh = x0, y + rowh, 0
        cx = round((x + w / 2) / G) * G
        cy = round((y + (body[4] - body[2]) / 2 + 4) / G) * G
        sheet.place(p, cx, cy)
        x += w
        rowh = max(rowh, h)
    return y + rowh


FLAG_NETS = {'main': {'power': ['VBUS', 'VBAT', 'GND', '+2V2', 'VP_DAC', 'OLED_VCC'], 'mcu': ['VDD_SOC']},
             'endcap': {'endcap': ['GND']}}


def build_main():
    root_uuid = U()
    proj = PRJ['main']
    out_dir = os.path.join(HW, 'main')
    os.makedirs(out_dir, exist_ok=True)
    sheet_syms = []
    for i, (key, title) in enumerate(SHEETS):
        su = U()
        sh = Sheet(proj, root_uuid, su, title, i + 2)
        parts = [p for p in D.PARTS.values() if p.board == 'main' and p.sheet == key]
        # big ICs first, then the rest
        parts.sort(key=lambda p: (-len(p.pins) if len(p.pins) > 2 else 0))
        endy = layout_parts(sh, parts)
        for j, net in enumerate(FLAG_NETS['main'].get(key, [])):
            sh.flag(net, 12 * G * (j + 1), round((endy + 10) / G) * G)
        sh.text(f'Sheet: {title}. Every pin carries a global label with its net name; see hardware/gen/design.py.', 20, 12, 2)
        fn = f'{key}.kicad_sch'
        open(os.path.join(out_dir, fn), 'w', encoding='utf-8').write(sh.render())
        sheet_syms.append(
            f'(sheet (at {20 + i * 60} 40) (size 50 25) (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))\n'
            f'  (uuid {q(su)})\n  (property "Sheetname" {q(title)} (at {20 + i * 60} 39.3 0) {eff(justify="left bottom")})\n'
            f'  (property "Sheetfile" {q(fn)} (at {20 + i * 60} 65.6 0) {eff(justify="left top")})\n'
            f'  (instances (project {q(proj)} (path {q("/" + root_uuid)} (page {q(str(i + 2))}))))\n)')
    root = Sheet(proj, root_uuid, None, 'Main board', 1)
    root.text('Solace Mini main board. Sheets: Power, MCU and memory, Audio, Storage/display/controls.\\n'
              'Generated from hardware/gen/design.py (single source of truth). 4-layer, 22 x 90.3 mm.', 20, 15, 2)
    extra = '\n'.join(sheet_syms) + '\n(sheet_instances (path "/" (page "1")))\n'
    open(os.path.join(out_dir, f'{proj}.kicad_sch'), 'w', encoding='utf-8').write(root.render(paper='A4', extra=extra))
    write_project(out_dir, proj)
    return root_uuid


def build_endcap():
    root_uuid = U()
    proj = PRJ['endcap']
    out_dir = os.path.join(HW, 'endcap')
    os.makedirs(out_dir, exist_ok=True)
    sh = Sheet(proj, root_uuid, None, 'End-cap board', 1)
    parts = [p for p in D.PARTS.values() if p.board == 'endcap']
    endy = layout_parts(sh, parts, maxw=280)
    sh.flag('GND', 12 * G, round((endy + 10) / G) * G)
    sh.text('End-cap board: encoder with push switch. Pull-ups and RC filters are on the main board.', 20, 12, 2)
    open(os.path.join(out_dir, f'{proj}.kicad_sch'), 'w', encoding='utf-8').write(
        sh.render(paper='A4', extra='(sheet_instances (path "/" (page "1")))\n'))
    write_project(out_dir, proj)


def write_project(out_dir, proj):
    lib = os.path.join('${KIPRJMOD}', '..', 'lib').replace('\\', '/')
    open(os.path.join(out_dir, 'sym-lib-table'), 'w').write(
        f'(sym_lib_table (version 7)\n  (lib (name "SolaceMini") (type "KiCad") (uri "{lib}/SolaceMini.kicad_sym") (options "") (descr "Solace Mini symbols"))\n)\n')
    open(os.path.join(out_dir, 'fp-lib-table'), 'w').write(
        f'(fp_lib_table (version 7)\n  (lib (name "SolaceMini") (type "KiCad") (uri "{lib}/SolaceMini.pretty") (options "") (descr "Solace Mini footprints"))\n)\n')
    pro = os.path.join(out_dir, f'{proj}.kicad_pro')
    if not os.path.exists(pro):
        open(pro, 'w').write('{\n  "meta": {"filename": "%s.kicad_pro", "version": 1},\n  "board": {},\n  "schematic": {},\n  "sheets": [],\n  "text_variables": {}\n}\n' % proj)


def write_symbol_lib():
    seen = {}
    for p in D.PARTS.values():
        seen.setdefault(p.sym, p)
    body = [lib_symbol(n, p).replace(q(D.LIB + ':' + n), q(n), 1) for n, p in seen.items()]
    body.append(flag_symbol().replace(q(D.LIB + ':PWR_FLAG'), q('PWR_FLAG'), 1))
    open(os.path.join(HW, 'lib', 'SolaceMini.kicad_sym'), 'w', encoding='utf-8').write(
        '(kicad_symbol_lib (version 20231120) (generator "solace_gen") (generator_version "8.0")\n' + '\n'.join(body) + '\n)\n')


if __name__ == '__main__':
    write_symbol_lib()
    build_main()
    build_endcap()
    print('ok')
