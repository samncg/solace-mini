"""Hand routing of the top end of the main board (y 64.5 .. 92).

Lanes arrive on F at y 65.9 from the MCU bundle, left to right:
    CS -7.6 | SCK -5.6  ENC_SW -5.2  MOSI -4.8 | PWR_EN -4.4 | ENC_B -3.5  ENC_A -3.0 | DC -2.4  RST -2.0 |
    FG -1.6  CHG -1.2  SCL -0.8  SDA -0.4
(the GPIO assignment was chosen so that this order needs no crossings).
J4 holes, left to right: CS DC RST MOSI SCK VCC GND (the module sits face up, so its pin 1 is on the right).
The OLED part below (route_fan / route_oled_power) supersedes the older notes in this docstring:
CS climbs the left edge on F; SCK drops to B and crosses the header row in the J4.7/J4.6 gap, then runs in the
channel between J4 and J5 to J4.3; DC and RST go up on B; the load switch cluster sits on B in the middle and
OLED_VCC runs right to J4.2.

F, right group: SDA / SCL / CHG / FG step right in a staircase.  SDA, SCL and CHG drop through vias to the
    charger U9 (back, DSBGA, signal balls on its left column); SDA / SCL / FG continue on F to the fuel gauge
    U10 (front, TDFN).  The I2C and CHG pull-ups sit on the steps of the staircase.
F, middle: PWR_EN, RST and DC drop to B just above the flash.  The rest fan out at 45 degrees to J4
    (SCK, MOSI), to the gap between J4.3 and J4.4 (CS, which then crosses to B and runs above J4 to J4.7) and to
    the J4 gaps under J5 (ENC_B, ENC_A: each with its RC network in its own lane).  ENC_SW climbs the left side,
    passes the J4.1/J4.2 gap and runs between the two header rows to J5.3.
B: RST and DC climb diagonally to the J4.5 / J4.6 holes.  TS_MR leaves the charger upwards and runs left
    above the flash to the power button SW1.  The OLED load switch U13 sits left of RST, its output reaches
    J4.2 through a via under the hole.  VBUS comes up the right edge and along y 68.1 to the charger; VSYS
    goes from the charger to the buck-boost U11 through an In2 island; POR_B (U11 PG) climbs the right edge
    on F.
"""
S, CP, PW = 0.127, 0.15, 0.25
F0 = 65.9

VSYS_ISLAND = [(5.4, 70.1), (7.6, 70.1), (7.6, 76.3), (5.4, 76.3)]


def route_fan(r):
    w, via = r.w, r.via
    # J4 holes, left to right: CS 7 | DC 6 | RST 5 | MOSI 4 | SCK 3 | VCC 2 | GND 1  (module face up, pin 1 right)
    # CS: the leftmost lane, straight up the left side
    w('OLED_CS#', 'F', S, (-7.6, F0), (-7.6, 85.9), 'J4.7')
    # SCK: to B at once, up beside the TS_MR lane, over the header row through the J4.7 / J4.6 gap,
    # along the channel between J4 and J5 and down into J4.3
    w('OLED_SCK', 'F', S, (-5.6, F0), (-5.6, 75.3), (-5.9, 75.6)); via('OLED_SCK', -5.9, 75.6)
    w('OLED_SCK', 'B', S, (-5.9, 75.6), (-5.9, 85.45), (-6.35, 85.9), (-6.35, 89.0), (2.54, 89.0), 'J4.3')
    w('OLED_MOSI', 'F', S, (-4.8, F0), (-4.8, 76.5), (0.0, 81.3), 'J4.4')
    # DC / RST: to B above the flash, DC up-left to J4.6, RST straight up to J4.5
    w('OLED_DC', 'F', S, (-2.4, F0), (-2.4, 74.35), 'B', (-3.2, 75.15), (-5.08, 77.03), (-5.08, 85.9), 'J4.6')
    w('OLED_RST#', 'F', S, (-2.0, F0), (-2.0, 74.85), 'B', (-2.0, 85.5), (-2.54, 86.04), 'J4.5')
    # encoder B / A: 45 degree fan into their lanes, RC network in the lane, then straight up to J5
    w('ENC_B', 'F', S, (-3.5, F0), (-3.5, 75.6), (1.27, 80.37), 'C86.1', 'R49.2')
    w('ENC_B_X', 'F', S, 'R49.1', 'R48.1', 'J5.2')
    w('ENC_A', 'F', S, (-3.0, F0), (-3.0, 75.2), (3.81, 82.01), 'C85.1', 'R47.2')
    w('ENC_A_X', 'F', S, 'R47.1', 'R46.1', 'J5.1')
    w('GND', 'F', S, 'C86.2', (3.1, 82.8)); via('GND', 3.1, 82.8)
    w('+3V3', 'F', S, 'R48.2', (2.6, 86.1), (3.1, 85.6)); via('+3V3', 3.1, 85.6)
    w('GND', 'F', S, 'C85.2', (5.6, 83.0)); via('GND', 5.6, 83.0)
    w('+3V3', 'F', S, 'R46.2', (5.6, 85.6)); via('+3V3', 5.6, 85.6)
    # encoder switch: its lane carries the RC network, then through the J4.7 / J4.6 gap and between the
    # header rows to J5.3
    w('ENC_SW#', 'F', S, (-5.2, F0), 'C87.1', 'R51.2')
    w('ENC_SW_X', 'F', S, 'R51.1', 'R50.1', (-5.2, 85.0), (-6.35, 86.15), (-6.35, 88.9), (-1.95, 88.9),
      (-1.95, 90.2), 'J5.3')
    w('GND', 'F', S, 'C87.2', (-4.18, 80.8)); via('GND', -4.18, 80.8)
    w('+3V3', 'F', S, 'R50.2', (-4.18, 84.4)); via('+3V3', -4.18, 84.4)


def route_oled_power(r):
    # load switch, ferrite and bulk cap on B in the middle, under the MOSI / encoder fan; VCC runs right to J4.2
    w, via = r.w, r.via
    w('OLED_PWR_EN', 'F', S, (-4.4, F0), (-4.4, 75.8), (-0.6, 79.6)); via('OLED_PWR_EN', -0.6, 79.6)
    w('OLED_PWR_EN', 'B', S, (-0.6, 79.6), (-0.6, 77.3), 'U13.3')
    w('OLED_PWR_EN', 'B', S, 'R11.1', (-0.6, 77.3))
    w('GND', 'B', S, 'R11.2', (0.3, 75.75)); w('GND', 'B', PW, 'U13.2', (0.3, 75.75)); via('GND', 0.3, 75.75)
    w('+3V3', 'B', PW, 'U13.1', (1.0, 75.4))
    w('+3V3', 'B', PW, 'C19.1', 'U13.1')
    w('GND', 'B', PW, 'C19.2', (2.2, 75.2))
    w('OLED_VSW', 'B', PW, 'U13.5', 'FB2.1')
    w('OLED_VSW', 'B', PW, 'U13.6', 'FB2.1')
    w('OLED_VCC', 'B', PW, 'FB2.2', 'C20.1')
    w('OLED_VCC', 'B', PW, 'FB2.2', (1.9, 80.6), (2.5, 81.2), (2.5, 83.4), (3.3, 84.2), (4.4, 84.2), (4.6, 84.4),
      (4.6, 86.2), 'J4.2')
    w('GND', 'B', PW, 'C20.2', (-0.55, 83.3)); via('GND', -0.55, 83.3)


def route_charger(r):
    w, via = r.w, r.via
    # staircase on F; vias down to the charger balls
    w('I2C_SDA', 'F', S, (-0.4, F0), (-0.4, 68.6), (4.1, 68.6), (4.1, 72.2), 'U10.8')
    w('I2C_SDA', 'B', S, (4.1, 72.2), (4.1, 71.4), 'U9.C1'); via('I2C_SDA', 4.1, 72.2)
    w('I2C_SCL', 'F', S, (-0.8, F0), (-0.8, 70.4), (3.6, 70.4), (3.6, 72.75), 'U10.7')
    w('I2C_SCL', 'B', S, (3.6, 72.75), (3.6, 71.0), 'U9.B1'); via('I2C_SCL', 3.6, 72.75)
    w('CHG_INT#', 'F', S, (-1.2, F0), (-1.2, 72.6), (3.0, 72.6), (3.0, 73.3), 'B', (3.0, 70.6), 'U9.A1')
    w('FG_ALRT#', 'F', S, (-1.6, F0), (-1.6, 73.8), (2.6, 73.8), 'U10.5')
    # pull-ups on the steps
    w('+3V3', 'F', S, 'R35.2', (3.1, 69.75)); via('+3V3', 3.1, 69.75)
    w('+3V3', 'B', S, 'R4.2', (3.1, 69.75))
    w('+3V3', 'F', S, 'R34.2', (2.55, 71.95)); via('+3V3', 2.55, 71.95)
    w('+3V3', 'F', S, 'R5.2', (1.0, 75.4)); via('+3V3', 1.0, 75.4)
    # TS / MR: up, then left above the flash to the power button
    w('TS_MR', 'B', S, 'U9.D1', (4.8, 73.75), (-6.4, 73.75), (-6.4, 74.6), (-6.9, 75.1), (-6.9, 82.78), 'SW1.1')
    # power balls
    w('VBUS', 'B', 0.3, (10.55, 66.0), (10.55, 67.8), (10.25, 68.1), (5.2, 68.1), (5.2, 70.3))
    w('VBUS', 'B', 0.2, (5.2, 70.3), 'U9.A2')
    w('VBUS', 'B', 0.3, (5.2, 69.3), 'C1.1')
    w('VSYS', 'B', 0.2, 'U9.B2', (5.6, 71.0), (5.95, 70.65)); via('VSYS', 5.95, 70.65)
    w('VBAT', 'B', 0.2, 'U9.C2', (5.6, 71.4))
    w('VBAT', 'B', 0.3, (5.6, 71.4), (6.6, 71.4), (7.4, 70.6), 'BT1.1'); via('VBAT', 6.6, 71.4)
    w('VBAT', 'F', 0.3, 'C3.1', (6.6, 71.4))
    w('GND', 'B', 0.2, 'U9.D2', (5.65, 72.25)); via('GND', 5.65, 72.25)
    # fuel gauge supply on F from the VBAT via
    w('VBAT', 'F', PW, (6.6, 71.4), (7.5, 72.3), (7.5, 77.1), 'C4.1')
    w('VBAT', 'F', S, (3.6, 77.1), 'U10.2', 'U10.3')
    w('GND', 'F', PW, 'U10.9', (2.2, 75.2)); via('GND', 2.2, 75.2)


def route_buckboost(r):
    w, via = r.w, r.via
    w('VSYS', 'B', 0.3, 'C2.1', 'C5.1', 'U11.1', 'U11.10')
    w('VSYS', 'B', 0.3, (6.4, 75.85), (6.4, 76.4)); via('VSYS', 6.4, 75.85)
    w('VSYS', 'B', PW, 'C6.1', (5.2, 75.09))
    w('BB_L1', 'B', 0.3, 'U11.9', (8.6, 76.9))
    w('BB_L2', 'B', 0.3, 'U11.7', (7.8, 77.9), (8.45, 78.55))
    w('GND', 'B', PW, 'U11.2', 'U11.3', 'U11.8')
    w('GND', 'B', 0.3, 'U11.8', (7.95, 77.4)); via('GND', 7.95, 77.4)
    w('+3V3', 'B', 0.4, 'U11.6', (7.2, 79.7))
    w('+3V3', 'B', 0.4, 'C7.1', 'C8.1')
    w('+3V3', 'B', 0.4, 'C7.1', (8.3, 80.1)); via('+3V3', 8.3, 80.1)
    w('+3V3', 'B', 0.4, 'C8.1', (8.3, 81.9)); via('+3V3', 8.3, 81.9)
    w('BB_FB', 'B', S, 'U11.4', 'R7.1', 'R6.2')
    w('+3V3', 'B', S, 'R6.1', (4.6, 80.55)); via('+3V3', 4.6, 80.55)
    # PG -> POR_B: via beside pin 5, F up the right edge, back to the B lane from the MCU
    w('POR_B', 'B', S, 'U11.5', (5.3, 79.05), 'F', (10.0, 79.05), (10.0, 66.4), 'B', (10.0, 66.0))


def route(r):
    route_fan(r)
    route_oled_power(r)
    route_charger(r)
    route_buckboost(r)


def planes(k):
    k.zone('VSYS', 'In2', VSYS_ISLAND, priority=2, clearance=0.2, thermal=False, name='VSYS island')
