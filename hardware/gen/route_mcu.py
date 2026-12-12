"""Hand routing around the MCU (U1, LQFP-100 on B at (0, 56.5), pin 1 top-left seen from the front).

Plan
  B interior (under the package body): a 10-lane bundle from the bottom-row pins (OLED, FG/CHG, I2C) runs
      straight up 2 mm, bends 45 degrees up-left and climbs in two groups to a via cluster under the top-left
      pins.  From there the lanes cross the top pin row on F and continue to the top of the board.
  F interior: the six microSD lanes climb the right half (x 2.9..5.4) to vias under their top-row pins.
  Bottom band (just inside the bottom row): via per pin for the signals that leave downwards on F
      (DAC_PWR_EN, I2S_OE#, SD_CD#) and the debug pads, plus the supply pins.
  Left band: via per pin for SWD (to the pads J6 on F), JTAG_MOD, supplies.  BOOT pins leave outward on B.
  In2: a VDD_SOC island under the package; it reaches out to the DCDC inductor L2 at the top-right.
"""
S, CP, PW = 0.127, 0.15, 0.25

TOP_IN, BOT_IN, L_IN, R_IN = 63.375, 49.625, -6.875, 6.875
TOP_OUT, BOT_OUT, L_OUT, R_OUT = 64.975, 48.025, -8.475, 8.475


def top(n): return -6.0 + 0.5 * (n - 1)
def right(n): return 62.5 - 0.5 * (n - 26)
def bot(n): return 6.0 - 0.5 * (n - 51)
def left(n): return 50.5 + 0.5 * (n - 76)


# bottom-row pin, net, column x in the cluster, via y
BUNDLE = [(65, 'OLED_SCK', -5.6, 60.9), (64, 'ENC_SW#', -5.2, 61.5), (63, 'OLED_MOSI', -4.8, 60.9),
          (62, 'OLED_PWR_EN', -4.4, 61.5), (61, 'OLED_DC', -2.4, 60.9), (60, 'OLED_RST#', -2.0, 61.5),
          (57, 'FG_ALRT#', -1.6, 60.9), (56, 'CHG_INT#', -1.2, 61.5), (53, 'I2C_SCL', -0.8, 60.9),
          (52, 'I2C_SDA', -0.4, 61.5)]
BEND_Y = 51.6
F_EXIT = 65.9            # F lanes stop here; route_top continues them

# microSD: net, lane x in the interior, top-row pin, via (x, y)
SD = [('SD_D1_M', 2.4, 14, (0.5, 62.85)), ('SD_D0', 2.9, 15, (1.0, 62.3)), ('SD_CLK_M', 3.4, 16, (1.5, 62.85)),
      ('SD_CMD', 3.9, 17, (2.0, 62.3)), ('SD_D3', 4.4, 21, (4.0, 62.85)), ('SD_D2', 4.9, 22, (4.5, 62.3))]


def route_interior(r):
    w, via = r.w, r.via
    for pin, net, cx, vy in BUNDLE:
        px = bot(pin)
        w(net, 'B', S, 'U1.%d' % pin, (px, BEND_Y), (cx, round(BEND_Y + px - cx, 3)), (cx, vy), 'F', (cx, F_EXIT))
    for net, lx, pin, (vx, vy) in SD:
        px = top(pin)
        d = lx - px
        ys = 60.8 - d
        w(net, 'F', S, (lx, 47.0), (lx, ys), (px, 60.8), (vx, vy), 'B', 'U1.%d' % pin)


def route_bottom_band(r):
    w, via, tap = r.w, r.via, r.tap
    w('SD_CD#', 'F', S, (-1.6, 47.0), (-1.6, 50.35), 'B', (-1.5, 50.0), 'U1.66')
    w('DBG_RX', 'B', S, 'U1.68', (-2.5, 50.35), 'F', 'TP6.1')
    w('VDD_SOC', 'B', S, 'U1.69', (-3.0, 52.0)); via('VDD_SOC', -3.0, 52.0)
    w('GND', 'B', S, 'U1.70', (-3.5, 50.35)); via('GND', -3.5, 50.35)
    w('+3V3', 'B', S, 'U1.71', (-4.0, 51.0)); via('+3V3', -4.0, 51.0)
    w('DBG_TX', 'B', S, 'U1.72', (-4.5, 50.35), 'F', (-3.9, 49.75), 'TP5.1')
    w('I2S_OE#', 'B', S, 'U1.73', (-5.0, 51.0), 'F', (-5.0, 47.25), (-4.75, 47.0))
    w('DAC_PWR_EN', 'B', S, 'U1.74', (-5.5, 50.35), 'F', (-5.5, 47.0))
    # pins 58/59 sit in the pocket between bundle lanes 60 (x 1.5) and 57 (x 3.0), under SD lane x 2.4
    w('GND', 'B', S, 'U1.59', (1.95, 50.35)); via('GND', 1.95, 50.35)
    w('+3V3', 'B', S, 'U1.58', (2.5, 51.0), (2.25, 51.25), (1.95, 51.25)); via('+3V3', 1.95, 51.25)
    w('+3V3', 'B', S, 'U1.51', (6.1, 47.4)); via('+3V3', 6.1, 47.4)      # VDDA_ADC: via below the row
    # +3V3 caps on F inside the bottom row (GPIO / DCDC_IN), fed from the pin 58 via
    w('+3V3', 'F', PW, (1.95, 51.25), (1.3, 50.6), (1.3, 49.9), 'C46.1', 'C24.1', 'C25.1')
    # ADC caps under the pin 51 via
    w('+3V3', 'F', PW, (6.1, 47.4), 'C44.1', 'C45.1')


def route_left_band(r):
    w, via, tap = r.w, r.via, r.tap
    w('JTAG_MOD', 'B', S, 'U1.76', (-6.3, 50.5), 'F', 'R15.1')
    tap('R15.2', -0.6, 0.0)
    w('SWCLK', 'B', S, 'U1.77', (-5.75, 51.0), 'F', (-7.2, 51.0), (-7.2, 57.87), 'J6.4')
    w('SWDIO', 'B', S, 'U1.78', (-6.3, 51.5), 'F', (-6.8, 51.5), (-6.8, 60.41), 'J6.2')
    w('GND', 'B', S, 'U1.79', (-5.75, 52.0)); via('GND', -5.75, 52.0)
    w('+3V3', 'B', S, 'U1.80', (-6.3, 52.5)); via('+3V3', -6.3, 52.5)
    w('VDD_SOC', 'B', S, 'U1.81', (-4.9, 53.0)); via('VDD_SOC', -4.9, 53.0)
    w('VDD_SOC', 'B', S, 'U1.91', (-6.3, 58.0), 'F', (-3.4, 58.0)); via('VDD_SOC', -3.4, 58.0)
    w('GND', 'B', S, 'U1.92', (-6.3, 58.6)); via('GND', -6.3, 58.6)
    w('+3V3', 'B', S, 'U1.95', (-6.3, 60.0)); via('+3V3', -6.3, 60.0)
    # SWD pad supplies, test pads
    # J6.5 / TP4 ground through the F pour
    w('+3V3', 'F', PW, 'J6.1', (-8.9, 61.68), (-9.4, 61.2)); via('+3V3', -9.4, 61.2)
    w('+3V3', 'F', PW, 'TP3.1', (-9.9, 60.7), (-9.4, 61.2))
    # +3V3 caps on B outside the left pin row (NVCC_GPIO), grounds into the B pour
    w('+3V3', 'F', PW, (-9.4, 61.2), (-9.09, 61.51), 'C47.1', 'C48.1')    # two more on F above J6
    w('+3V3', 'B', S, 'U1.95', 'C49.1', (-8.8, 59.7), (-8.8, 58.36), 'C50.1')
    w('+3V3', 'B', S, 'C49.1', 'C51.1')
    w('+3V3', 'B', S, 'C50.1', 'C52.1')
    # BOOT straps on B, outside the left pin row
    w('BOOT1', 'B', S, 'U1.99', (-9.9, 62.0), (-10.3, 62.2), 'R14.1')
    w('BOOT1', 'B', S, 'R14.1', 'TP2.1')
    w('+3V3', 'B', S, 'R14.2', (-9.4, 61.2))
    w('BOOT0', 'B', S, 'U1.100', (-9.15, 62.5), 'R16.1')
    w('BOOT0_PAD', 'B', S, 'R16.2', 'TP1.1')


def route_top_left(r):
    w, via, tap = r.w, r.via, r.tap
    w('OLED_CS#', 'B', S, 'U1.1', (-7.0, 64.175), 'F', (-7.6, 64.775), (-7.6, F_EXIT))
    # buttons on B: pin 2 below, pin 3 above, both outward-left; pull-ups / caps beside the switches
    w('BTN_BACK#', 'B', S, 'U1.2', (-5.5, 65.25), (-7.2, 66.95), 'SW3.1')
    w('BTN_BACK#', 'B', S, 'SW3.1#1', (-8.3, 69.8), (-8.3, 71.15), (-9.6, 71.15), 'C84.1')
    # 10k pull-ups sit on F right over the debounce caps: nothing may go under the switch front
    # (Alps land pattern: no copper between the front legs, and the body sits flat on the board)
    w('BTN_BACK#', 'B', S, (-9.5, 71.15), (-9.5, 71.4)); via('BTN_BACK#', -9.5, 71.4)
    w('BTN_BACK#', 'F', S, (-9.5, 71.4), 'R45.1')
    via('+3V3', -9.4, 72.6); w('+3V3', 'F', S, 'R45.2', (-9.4, 72.6))
    w('BTN_PLAY#', 'B', S, 'U1.3', (-5.0, 65.6), (-7.0, 67.6), (-7.0, 74.43), (-7.35, 74.78), 'SW2.1')
    w('BTN_PLAY#', 'B', S, 'SW2.1#1', (-8.3, 77.6), (-8.3, 79.0), (-9.6, 79.0), 'C83.1')
    w('BTN_PLAY#', 'B', S, (-9.5, 79.0), (-9.5, 79.25)); via('BTN_PLAY#', -9.5, 79.25)
    w('BTN_PLAY#', 'F', S, (-9.5, 79.25), 'R44.1')
    via('+3V3', -9.4, 80.6); w('+3V3', 'F', S, 'R44.2', (-9.4, 80.6))
    # QSPI flash U2 straight above pins 8..13 (B), nested so nothing crosses
    w('QSPI_CS#', 'B', S, 'U1.8', (-2.5, 68.39), 'U2.1')
    w('QSPI_CS#', 'B', S, 'R17.1', (-3.6, 68.39))
    w('+3V3', 'B', S, 'R17.2', (-4.0, 66.09), 'U1.5')
    w('QSPI_IO1', 'B', S, 'U1.9', (-2.0, 69.67), 'U2.2')
    w('QSPI_IO2', 'B', S, 'U1.10', (-1.5, 70.94), 'U2.3')
    w('QSPI_IO0', 'B', S, 'U1.11', (-1.0, 72.2), 'U2.5')
    w('QSPI_SCK_M', 'B', S, 'U1.12', 'R18.1')
    w('QSPI_SCK', 'B', S, 'R18.2', (-0.5, 70.94), 'U2.6')
    w('QSPI_IO3', 'B', S, 'U1.13', (0.0, 69.67), 'U2.7')
    w('+3V3', 'B', PW, 'U2.8', (1.52, 67.7))   # shares the C60 decap via
    w('GND', 'B', PW, 'U2.4', (-5.0, 72.2), (-4.3, 72.9)); via('GND', -3.95, 72.9)   # between the PWR_EN and ENC_B lanes
    w('GND', 'B', PW, (-4.3, 72.9), (-3.95, 72.9))
    tap('C60.1', 0.0, 0.7); tap('C60.2', 0.0, 0.7)
    w('+3V3', 'B', S, 'U1.5', (-4.0, 62.75)); via('+3V3', -4.0, 62.75)
    w('ENC_B', 'B', S, 'U1.6', (-3.5, 62.2), 'F', (-3.5, F_EXIT))
    w('ENC_A', 'B', S, 'U1.7', (-3.0, 62.75), 'F', (-3.0, F_EXIT))


def route_top_right(r):
    w, via, tap = r.w, r.via, r.tap
    w('VDD_SOC', 'B', S, 'U1.18', (2.5, 61.75)); via('VDD_SOC', 2.5, 61.75)
    w('GND', 'B', S, 'U1.19', (3.0, 65.55)); via('GND', 3.0, 65.55)
    w('+3V3', 'B', S, 'U1.20', (3.5, 66.1)); via('+3V3', 3.5, 66.1)
    w('+3V3', 'B', PW, 'U1.23', (5.0, 65.55)); via('+3V3', 5.0, 65.55)
    w('GND', 'B', PW, 'U1.24', (5.5, 66.1)); via('GND', 5.5, 66.1)
    w('DCDC_LP', 'B', 0.4, 'U1.25', (6.0, 65.4), (6.5, 65.9), 'L2.1')
    w('VDD_SOC', 'B', 0.4, 'L2.2', (8.43, 65.5)); via('VDD_SOC', 8.43, 65.5)
    w('VDD_SOC', 'B', S, 'U1.28', (5.9, 61.6)); via('VDD_SOC', 5.9, 61.6)


def route_decaps(r):
    w, via, tap = r.w, r.via, r.tap
    # VDD_SOC: bulk at the inductor, the rest on the island vias
    w('VDD_SOC', 'F', 0.4, 'C26.1', (8.43, 65.5))
    w('GND', 'F', 0.4, 'C26.2', (5.5, 66.1))
    w('VDD_SOC', 'F', PW, 'C27.1', (-3.4, 58.0))
    tap('C27.2', 0.0, 0.7)
    w('VDD_SOC', 'F', PW, 'C28.1', (-4.9, 53.0))
    w('GND', 'F', PW, 'C28.2', (-3.6, 52.6)); via('GND', -3.6, 52.6)
    w('VDD_SOC', 'F', PW, 'C29.1', (-3.0, 52.0))
    w('GND', 'F', PW, 'C29.2', (-1.9, 51.4)); via('GND', -1.9, 51.4)
    w('VDD_SOC', 'F', PW, 'C30.1', (2.5, 61.75))
    w('GND', 'F', PW, 'C30.2', (3.0, 63.6), (3.0, 65.55))
    w('VDD_SOC', 'F', PW, 'C31.1', (-4.39, 58.0))
    w('GND', 'F', PW, 'C31.2', (-6.0, 58.9), (-6.3, 58.6))
    w('VDD_SOC', 'F', PW, 'C33.1', (-3.4, 58.0))
    w('GND', 'F', PW, 'C33.2', (-3.6, 56.8)); via('GND', -3.6, 56.8)
    w('VDD_SOC', 'F', PW, 'C32.1', 'C26.1')
    w('GND', 'F', PW, 'C32.2', 'C26.2')


ISLAND = [(-5.3, 51.6), (4.8, 51.6), (4.8, 60.6), (6.5, 61.1), (9.0, 64.9), (9.0, 66.0), (7.9, 66.0),
          (5.6, 62.3), (2.1, 62.3), (2.1, 60.3), (-5.3, 60.3)]
OUTLINE = [(-10.75, 1.7), (10.75, 1.7), (10.75, 92.0), (-10.75, 92.0)]


def planes(k):
    k.zone('VDD_SOC', 'In2', ISLAND, priority=2, clearance=0.2, thermal=False, name='VDD_SOC island')
    # ground pours on both outer layers: every cap / shield ground pad lands on copper next to it,
    # and the pours are stitched to In1 by the many GND vias
    k.zone('GND', 'F', OUTLINE, priority=0, clearance=0.2, minw=0.2, thermal=False, name='GND pour F')
    k.zone('GND', 'B', OUTLINE, priority=0, clearance=0.2, minw=0.2, thermal=False, name='GND pour B')


def route_right(r):
    """Right pin column (26..50).  Inner vias at x 5.5 / 6.1, outer at 8.8 / 9.2 (B lanes for USB run at
    x 9.65 / 10.1 / 10.55 outside them).  F holds the caps and both crystals; their grounds go to the F pour."""
    w, via, tap = r.w, r.via, r.tap
    # USB: F up the right edge from the connector, then B to the pins
    # USB pair, 0.25 wide / 0.15 gap = ~95 ohm differential (F over the In1 GND plane, B over the In2 +3V3 plane);
    # it necks to 0.127 only for the last 0.2 mm into the 0.5 mm-pitch MCU pins
    # (the F pair steps right at y 22 to clear the C16 GND via, and back left at y 41 past the VBUS via and into the via pair)
    UW = 0.25
    w('USB_DP', 'F', UW, (9.45, 18.45), (9.45, 22.0), (9.7, 22.25), (9.7, 40.8), (9.55, 40.95), (9.55, 43.45), 'B', (9.655, 43.555), (9.655, 54.3))
    w('USB_DP', 'B', S, (9.655, 54.3), (9.655, 54.5), 'U1.42')
    w('USB_DN', 'F', UW, (9.85, 18.5), (9.85, 21.85), (10.1, 22.1), (10.1, 40.97), (9.95, 41.12), (9.95, 42.7), (10.05, 42.8), 'B', (10.055, 42.805), (10.055, 54.8))
    w('USB_DN', 'B', S, (10.055, 54.8), (10.055, 55.0), 'U1.41')
    w('VBUS', 'F', 0.3, (10.5, 17.15), (10.5, 41.5), 'B', (10.55, 41.55), (10.55, 56.4), (10.55, 66.0))
    w('VBUS', 'B', S, (10.55, 56.5), 'U1.38')
    w('VBUS', 'B', PW, 'C53.1', (10.55, 57.99))
    # PLL / GND / HIGH_IN / crystal
    w('NVCC_PLL', 'B', S, 'U1.50', (6.25, 50.2), 'F', 'C40.1'); w('NVCC_PLL', 'F', S, (6.25, 50.2), 'C41.1')
    w('GND', 'B', S, 'U1.49', (6.1, 51.0)); via('GND', 6.1, 51.0)
    w('+3V3', 'B', S, 'U1.48', (6.6, 51.5), (6.1, 51.75), 'F', 'C35.1'); w('+3V3', 'F', S, (6.1, 51.75), 'C34.1')
    w('XTALO', 'B', S, 'U1.47', (8.8, 52.0), 'F', (7.9, 51.1), 'C57.1', 'Y1.3')
    w('XTALI', 'B', S, 'U1.46', (9.2, 52.6), 'F', (10.45, 52.6), (10.45, 47.05), (10.2, 46.8), 'Y1.1')
    w('XTALI', 'F', S, (10.45, 52.6), 'C56.1')
    w('VDD_HIGH_CAP', 'B', S, 'U1.44', (5.5, 54.0), 'F', 'C37.1', 'C36.1')
    w('GND', 'B', S, 'U1.43', (8.85, 53.75)); via('GND', 8.85, 53.75)
    w('VDD_USB_CAP', 'B', S, 'U1.40', (5.5, 55.5), 'F', 'C42.1', 'C43.1')
    w('GND', 'B', S, 'U1.39', (8.85, 56.0)); via('GND', 8.85, 56.0)
    # RTC crystal
    w('RTC_XO', 'B', S, 'U1.37', (9.3, 57.0), 'F', 'Y2.2'); w('RTC_XO', 'F', S, 'Y2.2', 'C59.1')
    w('RTC_XI', 'B', S, 'U1.36', (8.8, 57.6), 'F', (8.8, 58.6), (9.2, 59.0), 'Y2.1'); w('RTC_XI', 'F', S, 'Y2.1', 'C58.1')
    w('VDD_SNVS_CAP', 'B', S, 'U1.35', (6.1, 58.0), 'F', 'C39.1')
    w('+3V3', 'B', S, 'U1.34', (5.5, 58.6), 'F', 'C38.1')
    w('GND', 'B', S, 'U1.32', (6.1, 59.5)); via('GND', 6.1, 59.5)
    w('POR_B', 'B', S, 'U1.31', (8.8, 60.0), 'F', 'C55.1'); w('POR_B', 'F', S, (8.8, 60.0), 'R13.1')
    w('POR_B', 'B', S, (8.8, 60.0), (10.0, 60.0), (10.0, 66.0))
    w('+3V3', 'F', S, 'R13.2', (8.8, 61.9))
    w('GND', 'B', S, 'U1.29', (6.1, 61.0)); via('GND', 6.1, 61.0)
    w('+3V3', 'B', S, 'U1.27', (8.8, 61.9), 'F', 'C23.1')
    w('DCDC_PSW', 'B', S, 'U1.26', (9.3, 62.5), 'F', (10.4, 62.5), 'C54.1', 'R12.2')
    w('+3V3', 'F', PW, 'R12.1', (8.6, 63.3), 'C22.1'); via('+3V3', 8.6, 63.3)
    # DCDC_IN bulk between the pin 20 / 24 vias
    w('+3V3', 'F', 0.4, 'C21.1', (3.5, 66.1))
    w('GND', 'F', 0.4, 'C21.2', (5.5, 66.1))


def route(r):
    route_interior(r)
    route_right(r)
    route_bottom_band(r)
    route_left_band(r)
    route_top_left(r)
    route_top_right(r)
    route_decaps(r)
