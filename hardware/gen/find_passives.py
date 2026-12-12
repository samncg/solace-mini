import json, sys, urllib.request, urllib.parse, re, time
Q = [
 ('C', '100nF', '0402', 'X7R|X5R', 16), ('C', '220nF', '0402', 'X7R|X5R', 10), ('C', '1uF', '0402', 'X5R|X7R', 25),
 ('C', '1uF', '0402', 'X5R|X7R', 10), ('C', '4.7uF', '0402', 'X5R', 6.3), ('C', '2.2uF', '0603', 'X5R|X7R', 10),
 ('C', '4.7uF', '0603', 'X5R|X7R', 10), ('C', '10uF', '0603', 'X5R|X7R', 16), ('C', '22uF', '0603', 'X5R', 6.3),
 ('C', '15uF', '0805', 'X5R|X7R', 6.3), ('C', '33pF', '0402', 'C0G|NP0', 25), ('C', '12pF', '0402', 'C0G|NP0', 25),
 ('C', '10nF', '0402', 'X7R', 16), ('C', '22uF', '0805', 'X5R', 6.3), ('C', '10uF', '0402', 'X5R', 6.3),
 ('R', '10kΩ', '0402', '', 0), ('R', '100kΩ', '0402', '', 0), ('R', '4.7kΩ', '0402', '', 0), ('R', '2.2kΩ', '0402', '', 0),
 ('R', '47kΩ', '0402', '', 0), ('R', '5.1kΩ', '0402', '', 0), ('R', '1kΩ', '0402', '', 0), ('R', '22Ω', '0402', '', 0),
 ('R', '33Ω', '0402', '', 0), ('R', '0Ω', '0402', '', 0), ('R', '200kΩ', '0402', '', 0), ('R', '75kΩ', '0402', '', 0),
 ('R', '511kΩ', '0402', '', 0), ('R', '91kΩ', '0402', '', 0), ('R', '12kΩ', '0402', '', 0),
]
def volts(desc):
    m = re.search(r'(\d+(?:\.\d+)?)V\b', desc); return float(m.group(1)) if m else 0
out = []
for kind, val, pkg, diel, vmin in Q:
    q = f"{pkg} {val.replace('Ω','')}" + ('' if kind == 'C' else ' resistor')
    url = 'https://jlcsearch.tscircuit.com/components/list.json?' + urllib.parse.urlencode({'search': q, 'limit': 200})
    try:
        d = json.load(urllib.request.urlopen(url, timeout=40))
    except Exception as e:
        print(val, pkg, 'ERR', e); continue
    best = []
    for c in d['components']:
        ds = c.get('description') or ''
        if c['package'] != pkg: continue
        if kind == 'C':
            if not re.search(r'(^|\s)' + re.escape(val) + r'(\s|$)', ds): continue
            if diel and not re.search(diel, ds): continue
            if volts(ds) < vmin: continue
        else:
            if 'Resistor' not in (c.get('category') or '') + ds and 'Ω' not in ds: continue
            if not re.search(r'(^|\s)' + re.escape(val) + r'(\s|$)', ds): continue
            if val != '0Ω' and '1%' not in ds: continue
        best.append(c)
    best.sort(key=lambda c: (not c['is_basic'], not c['is_preferred'], -(c['stock'] or 0)))
    if best:
        c = best[0]; print(f"{kind} {val:7} {pkg} C{c['lcsc']:<9} {'BASIC' if c['is_basic'] else ('pref' if c['is_preferred'] else 'ext'):5} stock {c['stock']:>9}  {c['mfr']}  {(c['description'] or '')[:60]}")
    else:
        print(kind, val, pkg, 'NONE')
    time.sleep(0.3)
