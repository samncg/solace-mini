"""Connection audit.

1. Round trip: the netlist KiCad exports from the schematic must equal design.py exactly.
2. Rule checks on the design itself (pull-ups, decoupling, voltage domains, unique nets).
3. Prints a readable net report (net -> ref.pin(pin name)) for a manual review.
"""
import os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
import design as D

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []


def fail(msg):
    fails.append(msg)


def parse_net(path):
    s = open(path, encoding='utf-8').read()
    nets = {}
    s = s[s.index('(nets'):]
    for m in re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)(.*?)\n\t\t\)', s, re.S):
        name = m.group(1).lstrip('/')
        nodes = set(re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2)))
        nets[name] = nodes
    return nets


def round_trip(board, path):
    got = parse_net(path)
    want = {k: set(v) for k, v in D.nets(board).items()}
    # KiCad names an unconnected-pin net "unconnected-(...)": ignore those
    got = {k: v for k, v in got.items() if not k.startswith('unconnected-')}
    got = {k: {n for n in v if not n[0].startswith('#')} for k, v in got.items()}
    got = {k: v for k, v in got.items() if v}
    if set(got) != set(want):
        fail(f'{board}: net names differ: only in schematic {set(got) - set(want)}, only in design {set(want) - set(got)}')
    for k in set(got) & set(want):
        if got[k] != want[k]:
            fail(f'{board}: net {k} differs: schematic-only {got[k] - want[k]}, design-only {want[k] - got[k]}')
    print(f'{board}: round trip compared {len(want)} nets')


def pinname(ref, pin):
    for p in D.PARTS[ref].pins:
        if p[0] == pin:
            return p[1]
    return '?'


RAILS = {'+3V3': 3.3, 'VSYS': 4.4, 'VBUS': 5.0, 'VBAT': 4.2, '+2V2': 2.2, '1V8_VA': 1.8, '1V8_CP': 1.8,
         '1V8_D': 1.8, 'VP_DAC': 3.3, 'OLED_VSW': 3.3, 'OLED_VCC': 3.3, 'VDD_SOC': 1.15, 'VDD_HIGH_CAP': 2.5,
         'VDD_SNVS_CAP': 1.1, 'NVCC_PLL': 1.1, 'VDD_USB_CAP': 2.5, 'GND': 0.0}

# pins whose absolute maximum is the 1.8 V rail (VL / VCCB / VREF1 / oscillator VDD domain)
LOW_V_PINS = {('U3', p) for p in ('1', '2', '34', '37', '38', '39')} | \
             {('U7', p) for p in ('11', '12', '13', '14')} | {('U8', '3'), ('U8', '4')} | \
             {('X1', '1'), ('X2', '1'), ('X1', '3'), ('X2', '3')} | {('U15', p) for p in ('1', '3', '4', '6')}


def rules():
    N = D.nets()
    by_net = {k: set(v) for k, v in N.items()}
    two = {r: p for r, p in D.PARTS.items() if len(p.pins) == 2 and p.sym in ('R', 'C', 'L', 'FB', 'NETTIE')}

    def other(ref, net):
        c = D.PARTS[ref].conn
        return c['2'] if c['1'] == net else c['1']

    # 1. open-drain / open-collector outputs need exactly one pull-up
    for ref, p in D.PARTS.items():
        for num, name, t in p.pins:
            net = p.conn[num]
            if t == 'oc' and net:
                pulls = [r for r, q in two.items() if q.sym == 'R' and net in q.conn.values()
                         and other(r, net) in RAILS and RAILS[other(r, net)] > 0]
                if len(pulls) != 1:
                    fail(f'{ref}.{name} ({net}) has {len(pulls)} pull-ups')
    # 2. every power-in pin of an IC has a capacitor on its net (except GND)
    for ref, p in D.PARTS.items():
        if len(p.pins) <= 2 or ref.startswith(('J', 'SW', 'BT', 'TP')):
            continue
        for num, name, t in p.pins:
            net = p.conn[num]
            if t == 'pi' and net and net != 'GND':
                caps = [r for r, q in two.items() if q.sym == 'C' and net in q.conn.values()]
                if not caps:
                    fail(f'{ref}.{name} power pin on {net} has no capacitor')
    # 3. 1.8 V pins must never share a net with a 3.3 V driver or a pull-up above 1.8 V
    for ref, num in LOW_V_PINS:
        net = D.PARTS[ref].conn[num]
        if net == 'GND':
            continue
        for r2, n2 in by_net[net]:
            if r2 == 'U1':
                fail(f'{ref}.{num} ({net}) is 1.8 V but meets the MCU (3.3 V) pin {n2}')
            if r2 in two and D.PARTS[r2].sym == 'R':
                o = other(r2, net)
                if o in RAILS and RAILS[o] > 1.9:
                    fail(f'{ref}.{num} ({net}) pulled to {o}')
    # 4. oscillator OE dividers give <= 1.9 V from 3.3 V
    for en in ('OSC44', 'OSC48'):
        top = [r for r, q in two.items() if set(q.conn.values()) == {f'{en}_EN', f'{en}_EN18'}][0]
        bot = [r for r, q in two.items() if set(q.conn.values()) == {f'{en}_EN18', 'GND'}][0]
        v = 3.3 * val(D.PARTS[bot].value) / (val(D.PARTS[top].value) + val(D.PARTS[bot].value))
        if not 1.2 <= v <= 1.9:
            fail(f'{en} OE level {v:.2f} V')
        print(f'{en} OE high level {v:.2f} V (VDD 1.8 V, VIH >= 0.7 VDD = 1.26 V)')
    # 5. regulator feedback dividers
    for ref, vfb, top_net, fb_net, want in (('U11', 0.5, '+3V3', 'BB_FB', 3.3), ('U12', 0.6, '+2V2', 'PRE_FB', 2.2)):
        top = [r for r, q in two.items() if set(q.conn.values()) == {top_net, fb_net}][0]
        bot = [r for r, q in two.items() if set(q.conn.values()) == {fb_net, 'GND'}][0]
        v = vfb * (1 + val(D.PARTS[top].value) / val(D.PARTS[bot].value))
        print(f'{ref} output {v:.3f} V (target {want})')
        if abs(v - want) > 0.05:
            fail(f'{ref} output {v:.3f} V')
    # 6. no net named twice with different case, every net has >= 2 nodes
    for k, v in N.items():
        if len(v) < 2:
            fail(f'net {k} has one node')
    low = defaultdict(list)
    for k in N:
        low[k.lower()].append(k)
    for k, v in low.items():
        if len(v) > 1:
            fail(f'nets differ only in case: {v}')
    # 7. every NC pin is really meant to be NC (listed here)
    allowed_nc = {('U1', p) for p in ('4', '54', '55', '30', '33', '45', '67', '75', '89', '90', '93', '94', '96', '97', '98')} | \
                 {('U3', p) for p in ('3', '12', '15', '29', '32', '33', '36', '40')} | \
                 {('J2', 'A8'), ('J2', 'B8'), ('J6', '3'), ('U4', '4'), ('U5', '4'), ('U6', '4'), ('U13', '4'), ('U7', '6'),
                  ('J1', '4')}
    for ref, p in D.PARTS.items():
        for num, net in p.conn.items():
            if net is None and (ref, num) not in allowed_nc:
                fail(f'{ref}.{num} unexpectedly unconnected')
    # 8. every MCU GPIO net used matches PINMUX (spot list of critical functions)
    expect = {'41': 'USB_DN', '42': 'USB_DP', '31': 'POR_B', '26': 'DCDC_PSW', '25': 'DCDC_LP', '76': 'JTAG_MOD',
              '77': 'SWCLK', '78': 'SWDIO', '52': 'I2C_SDA', '53': 'I2C_SCL', '86': 'I2S_LRCK', '87': 'I2S_BCLK',
              '88': 'I2S_SDOUT', '12': 'QSPI_SCK_M', '8': 'QSPI_CS#', '16': 'SD_CLK_M', '17': 'SD_CMD',
              '100': 'BOOT0', '99': 'BOOT1', '46': 'XTALI', '47': 'XTALO', '36': 'RTC_XI', '37': 'RTC_XO'}
    for pin, net in expect.items():
        if D.PARTS['U1'].conn[pin] != net:
            fail(f'U1.{pin} is {D.PARTS["U1"].conn[pin]}, expected {net}')
    # 9. AVC4T774 channels: A/B nets pair up and DIR matches who drives (high = A->B, low = B->A)
    u7 = D.PARTS['U7'].conn
    for a, b, d, src_a in (('3', '14', '1', True), ('4', '13', '2', False), ('5', '12', '7', False)):
        pair = (u7[a], u7[b])
        ok = {('I2S_SDOUT', 'DAC_SDIN'), ('I2S_BCLK', 'DAC_SCLK'), ('I2S_LRCK', 'DAC_LRCK')}
        if pair not in ok:
            fail(f'U7 channel A{a}/B{b} pairs {pair}')
        if (u7[d] == '+3V3') != (pair[0] == 'I2S_SDOUT'):
            fail(f'U7 DIR pin {d} is {u7[d]} for {pair}')
    u8 = D.PARTS['U8'].conn   # PCA9306 channel pairs are 3<->6 and 4<->5
    if {(u8['3'], u8['6']), (u8['4'], u8['5'])} != {('DAC_SDA', 'I2C_SDA'), ('DAC_SCL', 'I2C_SCL')}:
        fail(f'U8 channels mispaired: {u8}')
    if u7['8'] != 'GND' or u7['11'] != 'GND':
        fail('U7 unused channel 4 must be B->A with B4 grounded')


def val(s):
    m = re.match(r'([\d.]+)\s*([kM]?)', s)
    return float(m.group(1)) * {'': 1, 'k': 1e3, 'M': 1e6}[m.group(2)]


def report(path):
    N = D.nets()
    with open(path, 'w', encoding='utf-8') as f:
        for k in sorted(N, key=lambda s: (s != 'GND', s)):
            nodes = sorted(N[k], key=lambda x: (x[0][0], int(re.sub(r'\D', '', x[0]) or 0), x[1]))
            f.write(f'{k} ({len(nodes)}): ' + ', '.join(f'{r}.{p}({pinname(r, p)})' if len(D.PARTS[r].pins) > 2
                                                         else f'{r}[{D.PARTS[r].value}]' for r, p in nodes) + '\n')


if __name__ == '__main__':
    round_trip('main', os.path.join(HW, 'main', 'solace_main.net'))
    if os.path.exists(os.path.join(HW, 'endcap', 'solace_endcap.net')):
        round_trip('endcap', os.path.join(HW, 'endcap', 'solace_endcap.net'))
    rules()
    report(os.path.join(HW, 'gen', 'net_report.txt'))
    print('FAILS:' if fails else 'all checks passed')
    for x in fails:
        print('  -', x)
