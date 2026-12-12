"""Main board: placement and hand-specified routing (run with KiCad's python).

Case coordinates (see pcbkit). Front (F) = display side, back (B) = battery side.
Height limits: front under the display module (y 14..89.5) <= 1.0 mm; back under the battery
(y < 64.8) <= 2.2 mm; elsewhere free.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import pcbkit
import design as D
from route_main import route

OUT = os.path.join(pcbkit.HW, 'main', 'solace_main.kicad_pcb')

# ref: (x, y, rot, side)
PL = {
    # ---------------- connectors and mechanics
    'J1': (-4.0, 8.65, 90, 'F'),       # jack, mouth at the bottom wall
    'J2': (7.3, 7.47, 90, 'F'),        # USB-C, mouth at the right wall
    'J3': (2.2, 34.0, 270, 'B'),       # microSD; shell front at x 11.77 (just inside the side wall), card slot through the wall
    'J4': (7.62, 87.5, 270, 'F'),      # OLED module header holes. The module sits face up, so its pin 1 (GND)
                                       # lands on the RIGHT (x +7.62) and CS on the left
    'J5': (3.81, 90.7, 90, 'B'),       # wire link to the end-cap board
    'J6': (-8.1, 59.14, 270, 'F'),        # SWD bring-up pads
    'SW1': (-9.15, 84.0, 90, 'B'),     # power (plunger to the left wall)
    'SW2': (-9.15, 76.0, 90, 'B'),     # play
    'SW3': (-9.15, 68.2, 90, 'B'),     # back
    # ---------------- MCU and memory (back)
    'U1': (0.0, 56.5, 270, 'B'),
    'U2': (-2.23, 70.3, 0, 'B'),       # flash: CS/IO1/IO2 left column, IO3/CLK/IO0 right column
    'R18': (-0.5, 66.3, 90, 'B'),      # QSPI SCK series, in the SCK lane
    'L2': (7.6, 66.75, 180, 'B'),        # DCDC inductor
    'R17': (-3.6, 67.0, 270, 'B'), 'C60': (2.0, 67.0, 0, 'F'),
    # MCU decoupling on the front (vias beside each supply pin)
    'C29': (-2.25, 52.6, 0, 'F'), 'C47': (-9.6, 62.9, 180, 'F'), 'C48': (-9.6, 63.9, 180, 'F'), 'C46': (0.2, 49.6, 180, 'F'),
    'C21': (4.25, 67.0, 0, 'F'), 'C22': (8.9, 64.4, 0, 'F'), 'C23': (8.0, 61.5, 180, 'F'), 'C24': (0.2, 48.6, 180, 'F'),
    'C25': (0.2, 47.6, 180, 'F'), 'C30': (3.2, 62.4, 90, 'F'), 'R12': (9.8, 63.3, 0, 'F'), 'C54': (10.4, 62.0, 270, 'F'),
    'C55': (7.7, 60.3, 180, 'F'), 'R13': (9.4, 61.0, 90, 'F'), 'C38': (7.2, 59.0, 0, 'F'), 'C39': (7.2, 58.0, 0, 'F'),
    'Y2': (10.1, 58.3, 270, 'F'), 'C58': (10.4, 60.1, 90, 'F'), 'C59': (10.4, 56.3, 270, 'F'),
    'C53': (9.85, 58.5, 90, 'B'), 'C42': (7.0, 55.75, 0, 'F'), 'C43': (7.0, 56.75, 0, 'F'),
    'C36': (7.0, 54.75, 0, 'F'), 'C37': (7.0, 53.75, 0, 'F'),
    'Y1': (8.75, 47.9, 90, 'F'), 'C56': (9.95, 53.3, 180, 'F'), 'C57': (8.4, 50.45, 0, 'F'),
    'C34': (7.0, 52.75, 0, 'F'), 'C35': (5.65, 52.75, 90, 'F'), 'C40': (6.45, 49.2, 270, 'F'), 'C41': (5.6, 49.2, 270, 'F'),
    'C44': (6.0, 46.6, 180, 'F'), 'C45': (6.0, 45.7, 180, 'F'), 'C49': (-9.3, 59.49, 270, 'B'),
    'C31': (-4.9, 58.9, 180, 'F'), 'C50': (-9.3, 57.55, 270, 'B'),
    'C32': (7.0, 67.4, 180, 'F'), 'C51': (-10.25, 59.49, 270, 'B'), 'C33': (-3.0, 57.3, 270, 'F'), 'C52': (-10.25, 57.55, 270, 'B'),
    'C26': (7.0, 66.2, 180, 'F'), 'C27': (-3.4, 59.2, 90, 'F'), 'C28': (-4.0, 53.75, 0, 'F'),
    'R14': (-10.3, 61.7, 270, 'B'), 'R16': (-9.15, 63.9, 90, 'B'), 'R15': (-7.4, 49.75, 180, 'F'),
    'TP1': (-10.2, 64.55, 0, 'B'), 'TP2': (-10.2, 63.15, 0, 'B'), 'TP3': (-10.15, 59.6, 0, 'F'), 'TP4': (-9.4, 56.0, 0, 'F'),
    'TP5': (-3.9, 47.6, 0, 'F'), 'TP6': (-2.5, 47.6, 0, 'F'),
    'TP7': (10.0, 68.5, 0, 'F'),       # POR_B reset pad, sits on the POR_B lane up the right edge
    'R42': (2.92, 41.6, 270, 'F'), 'R43': (0.0, 42.6, 270, 'F'),
    # ---------------- audio (back, bottom).  DAC rot 180: HP pins face the jack, I2S/MCLK face up,
    # analog supply faces right, charge pump faces left
    'U3': (-1.6, 17.2, 180, 'B'),
    # VCP charge pump column (signal pad inner/right, ground pad outer/left)
    'C17': (-6.9, 19.8, 180, 'B'), 'C67': (-6.9, 18.2, 180, 'B'), 'C70': (-6.9, 16.6, 180, 'B'),
    'C68': (-6.9, 15.0, 180, 'B'), 'C71': (-6.9, 13.4, 0, 'B'), 'C69': (-6.9, 11.8, 180, 'B'),
    'C18': (-6.9, 21.6, 90, 'F'), 'FB1': (-8.6, 21.12, 0, 'F'),
    # VA side
    'C66': (2.0, 13.5, 180, 'B'), 'C63': (3.8, 17.0, 270, 'B'), 'C65': (6.4, 17.0, 270, 'B'),
    'C64': (5.3, 14.2, 0, 'B'), 'C61': (3.6, 17.5, 180, 'F'), 'C62': (3.6, 16.05, 180, 'F'),
    'C72': (1.0, 19.0, 90, 'F'),
    # 1V8_D LDO beside the VA side
    'U6': (6.6, 22.6, 0, 'B'), 'C15': (3.7, 22.1, 90, 'B'), 'C16': (9.9, 22.6, 90, 'B'),
    'C73': (-3.4, 21.0, 90, 'F'), 'C74': (-1.1, 19.0, 180, 'F'),
    # VA and VCP LDOs under the jack
    'U4': (-8.9, 4.3, 90, 'B'), 'C11': (-6.1, 3.2, 0, 'B'), 'C12': (-6.1, 5.4, 0, 'B'),
    'U5': (-8.9, 8.9, 90, 'B'), 'C13': (-6.1, 8.0, 0, 'B'), 'C14': (-6.1, 10.2, 0, 'B'),
    'R19': (-10.3, 57.2, 90, 'F'), 'R20': (-8.2, 22.4, 90, 'B'),
    # jack sleeve net ties (front, between the jack pads)
    'NT1': (-0.4, 5.65, 0, 'F'), 'NT2': (-7.6, 5.65, 180, 'F'),
    # USB: ESD array on the back under the receptacle, CC resistors on the front strip beside it
    'U14': (9.2, 14.8, 90, 'B'), 'R1': (3.2, 5.9, 0, 'B'), 'R2': (3.2, 9.3, 0, 'B'),
    # clock: oscillators and mux in the left strip above the DAC
    'U15': (-4.6, 24.5, 270, 'B'), 'R29': (-2.3, 22.5, 270, 'B'),
    'X1': (-4.65, 29.25, 0, 'B'), 'X2': (-8.65, 29.25, 0, 'B'),
    'C75': (-6.6, 29.55, 90, 'F'), 'C76': (-9.6, 26.35, 270, 'F'), 'C77': (-5.6, 22.9, 90, 'F'),
    'R23': (-3.85, 27.15, 0, 'B'), 'R24': (-5.95, 27.15, 180, 'B'), 'R27': (-8.3, 25.95, 0, 'B'), 'R28': (-8.3, 24.85, 180, 'B'),
    'R21': (-5.6, 31.9, 270, 'B'), 'R22': (-4.25, 32.45, 270, 'B'), 'R25': (-9.6, 31.9, 270, 'B'), 'R26': (-8.06, 31.5, 0, 'B'),
    # translators
    'U7': (-6.8, 37.6, 0, 'B'), 'C78': (-8.45, 38.6, 90, 'F'), 'C79': (-7.3, 35.85, 0, 'F'), 'R30': (-4.15, 39.2, 90, 'F'),
    'U8': (-6.6, 42.8, 270, 'B'), 'R31': (-6.9, 44.65, 270, 'F'), 'C80': (-8.1, 43.45, 180, 'F'),
    'R32': (-3.15, 44.45, 0, 'F'), 'R33': (-3.15, 43.4, 0, 'F'),
    'R10': (-5.5, 44.4, 270, 'F'),
    # 2.2 V pre-regulator in the strip between the microSD and the MCU
    'U12': (3.3, 44.75, 180, 'B'), 'L3': (7.6, 44.4, 0, 'B'), 'C9': (-0.1, 43.55, 180, 'B'), 'C10': (8.0, 46.6, 180, 'B'),
    'R8': (0.0, 45.3, 90, 'B'), 'R9': (0.95, 45.3, 270, 'B'),
    # microSD support (front, beside the socket pins)
    'R36': (3.95, 33.96, 0, 'F'), 'R37': (1.97, 38.36, 0, 'F'), 'R38': (0.51, 39.46, 0, 'F'), 'R39': (6.36, 30.75, 270, 'F'),
    'R40': (5.41, 32.86, 0, 'F'), 'R41': (-1.09, 40.56, 0, 'F'), 'C81': (1.6, 35.06, 0, 'F'), 'C82': (-0.7, 35.06, 0, 'F'),
    # ---------------- power, top end.  Charger U9 sits right of the flash between the battery pads BT1 and
    # the buck-boost U11; the fuel gauge U10 is on the front (0.8 mm TDFN) where the I2C lanes arrive.
    'BT1': (9.2, 71.6, 90, 'B'),
    'U9': (5.0, 71.2, 90, 'B'), 'C1': (5.85, 69.3, 0, 'B'), 'C2': (6.25, 73.35, 0, 'B'), 'C3': (6.6, 72.6, 90, 'F'),
    'R3': (-1.2, 74.26, 90, 'B'), 'R4': (3.6, 69.9, 270, 'B'),
    'U10': (3.35, 75.2, 180, 'F'), 'C4': (3.35, 77.1, 180, 'F'), 'R5': (1.0, 74.31, 90, 'F'),
    'R34': (2.3, 70.91, 90, 'F'), 'R35': (2.6, 69.11, 90, 'F'),
    'U11': (6.4, 77.4, 0, 'B'), 'L1': (9.45, 77.6, 90, 'B'), 'C5': (6.25, 74.75, 0, 'B'), 'C6': (4.4, 75.6, 90, 'B'),
    'C7': (6.4, 80.1, 180, 'B'), 'C8': (6.4, 81.9, 180, 'B'), 'R6': (4.6, 79.4, 270, 'B'), 'R7': (4.6, 77.5, 270, 'B'),
    # OLED load switch on the back, left of the RST/DC lanes; its output reaches J4.2 through a via
    'U13': (0.6, 77.6, 90, 'B'), 'C19': (2.25, 77.0, 270, 'B'), 'R11': (-1.1, 76.4, 270, 'B'),
    'FB2': (0.9, 80.1, 90, 'B'), 'C20': (0.9, 82.75, 90, 'B'),
    # buttons
    'R44': (-10.2, 79.8, 90, 'F'), 'C83': (-10.2, 79.8, 90, 'B'), 'R45': (-10.2, 71.8, 90, 'F'), 'C84': (-10.2, 71.8, 90, 'B'),
    # encoder RC networks: each sits in its own lane under J4 (front), cap first, series R, pull-up last
    'C85': (4.32, 82.5, 0, 'F'), 'R47': (3.81, 84.4, 270, 'F'), 'R46': (4.32, 85.9, 0, 'F'),
    'C86': (1.78, 82.8, 0, 'F'), 'R49': (1.27, 84.6, 270, 'F'), 'R48': (1.78, 86.1, 0, 'F'),
    'C87': (-4.69, 80.0, 0, 'F'), 'R51': (-5.2, 82.3, 270, 'F'), 'R50': (-4.69, 83.7, 0, 'F'),
}


def build():
    k = pcbkit.Kit()
    k.load_netlist(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'main', 'solace_main.net'))
    assert len(k.links) > 150, 'netlist not read'
    k.rules()
    k.rounded_outline()
    for ref, p in D.PARTS.items():
        if p.board != 'main':
            continue
        if ref in PL:
            x, y, r, s = PL[ref]
            k.place(p, x, y, r, s)
    # tact switches: the two pads numbered 1 (and 2) are joined inside the part
    for ref in ('SW1', 'SW2', 'SW3'):
        if ref in k.fps:
            k.fps[ref].SetDuplicatePadNumbersAreJumpers(True)
    route(k)
    # front-side artwork (under the display module): the portrait in the open area above the jack,
    # upright with the jack end on the left, slid toward the jack so no part lands on the face, and the name in the clear strips beside the oscillators
    import art
    print('portrait outlines', art.portrait(k, 0.0, 24.5, 20.4, side='F', rot=90))
    print('labels', art.label(k, 'Solace Mini', 3.75, 54.25, 1.4, 13.4),
          art.label(k, 'ncgg.dev', 0.25, 55.4, 1.1, 9.6))
    return k


if __name__ == '__main__':
    k = build()
    k.save(OUT)
    pcbkit.dump(k, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'geometry.json'))
    missing = [r for r, p in D.PARTS.items() if p.board == 'main' and r not in PL]
    print('placed', len(k.fps), 'missing', len(missing))
