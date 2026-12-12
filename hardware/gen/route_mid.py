"""Hand routing, middle band (y 20..48): clock block, translators, DAC lanes, microSD, 2.2 V buck.

Layer use in this band
  F : DAC-side 1.8 V bundle (SCLK, LRCK, SDIN, SDA, SCL, pitch 0.4) rising from the DAC vias and
      peeling off into U7; the four control lanes along the left edge (INT -10.5, OSC48 -10.1,
      OSC44 -9.7, RST -9.3); the seven microSD lanes fanning out from the socket over its body; +2V2 at x 8.7.
  B : clock block, translators, I2S lanes down the left edge (SDOUT -10.65, BCLK -10.3, LRCK -9.95),
      DAC I2C dropping beside U8 (it runs up F past the socket pins), I2C bus from U8 to the MCU under its bottom pins,
      the buck and DAC_PWR_EN.
"""
S, CP, PW = 0.127, 0.15, 0.25

# microSD lanes: (net at the socket, socket pin, lane x, end x at y 45.8)
SD_ROWS = [('SD_D2', 'J3.1', 6.36, 1.4), ('SD_D3', 'J3.2', 4.9, 0.9), ('SD_CMD', 'J3.3', 3.44, 0.4),
           ('SD_CLK', 'J3.5', 2.92, -0.1), ('SD_D0', 'J3.7', 1.46, -0.6), ('SD_D1', 'J3.8', 0.0, -1.1),
           ('SD_CD#', 'J3.9', -1.6, -1.6)]
SD_PULL = {'SD_D2': 'R39', 'SD_D3': 'R40', 'SD_CMD': 'R36', 'SD_D0': 'R37', 'SD_D1': 'R38', 'SD_CD#': 'R41'}
SD_VX = -1.95      # layer-change vias of the socket rows, just inside the pin row (under the housing)
SD_TOP = 47.0      # lanes continue into the MCU from here (route_mcu)
# above the socket the lanes close up to a 0.5 mm group at x 2.9..5.4 (order D1 D0 CLK CMD D3 D2 kept)
SD_UP = {'SD_D2': [(6.36, 44.0), (4.9, 45.46), (4.9, SD_TOP)],
         'SD_D3': [(4.9, 43.6), (4.4, 44.1), (4.4, SD_TOP)],
         'SD_CMD': [(3.44, 43.2), (3.9, 43.66), (3.9, SD_TOP)],
         'SD_CLK_M': [(2.92, 43.2), (3.4, 43.68), (3.4, SD_TOP)],
         'SD_D0': [(1.46, 43.6), (2.9, 45.04), (2.9, SD_TOP)],
         'SD_D1_M': [(0.0, 43.9), (2.4, 46.3), (2.4, SD_TOP)], 'SD_CD#': [(-1.6, SD_TOP)]}


def route_clock(r):
    w, via, tap = r.w, r.via, r.tap
    # ---- 22.5792 MHz (X1) -> 33R (R23) -> mux I0 (U15.3); 100k (R24) to GND at the mux input
    w('OSC44_OUT', 'B', S, 'X1.3', (-4.36, 27.75), 'R23.1')
    w('OSC44_CLK', 'B', S, 'R23.2', (-3.5, 26.55), 'U15.3')
    w('OSC44_CLK', 'B', S, 'R24.1', (-5.44, 26.56), (-3.8, 26.56), (-3.62, 26.4))
    tap('R24.2', -0.29, -0.7)
    # ---- 24.576 MHz (X2) -> 33R (R27) -> mux I1 (U15.1); 100k (R28) to GND
    w('OSC48_OUT', 'B', S, 'X2.3', (-8.81, 27.6), 'R27.1')
    w('OSC48_CLK', 'B', S, 'R27.2', (-5.55, 25.95))
    w('OSC48_CLK', 'B', S, 'R27.2', 'R28.1')
    w('GND', 'B', PW, 'R28.2', (-9.6, 25.2)); via('GND', -9.6, 25.2)
    w('GND', 'F', PW, 'C76.2', (-9.6, 25.2))
    # ---- mux: GND via under the body, Y -> 22R (R29) -> DAC MCLK (routed with the DAC)
    tap('U15.2', 0.0, -1.14)
    w('MCLK_MUX', 'B', S, 'U15.4', 'R29.1')
    # ---- oscillator supplies: 1V8_D via beside each VDD pin, 100 nF on F directly above
    w('1V8_D', 'B', PW, 'X1.4', (-6.6, 28.5)); via('1V8_D', -6.6, 28.5)
    w('1V8_D', 'B', PW, 'X2.4', (-9.6, 27.4)); via('1V8_D', -9.6, 27.4)
    w('1V8_D', 'F', 0.2, 'C73.1', (-3.4, 20.52), (-4.6, 20.52), (-4.6, 22.2))   # DAC 1V8_D -> clock block
    w('1V8_D', 'F', 0.2, (-4.6, 22.2), (-5.05, 22.65), (-5.05, 24.6), (-6.2, 25.75), (-6.2, 28.1), (-6.6, 28.5), 'C75.1')
    w('1V8_D', 'F', PW, (-6.6, 28.5), (-7.7, 27.4), (-9.6, 27.4), 'C76.1')
    # 1V8_D on to the translators: up x -8.3 to the U7 VCCB via
    w('1V8_D', 'F', PW, (-7.7, 27.4), (-8.3, 28.0), (-8.3, 34.3), (-8.5, 34.5))
    via('1V8_D', -8.5, 34.5)
    w('1V8_D', 'B', PW, (-8.5, 34.5), 'U7.15')
    # on over U7 (F, through the gap between its thermal vias) to U8 VREF1
    w('1V8_D', 'F', 0.2, (-8.5, 34.5), (-8.5, 35.5), (-8.15, 35.85), 'C79.1', (-7.78, 36.45), (-7.2, 36.45),
      (-6.75, 36.9), (-6.75, 41.55), (-6.3, 42.0))
    via('1V8_D', -6.3, 42.0)
    w('1V8_D', 'B', S, (-6.3, 42.0), (-5.38, 43.13), 'U8.2')
    # ---- grounds: C75 / X2 / R26 share one via; X1 and R22 return to the socket shell pad J3.13
    w('GND', 'F', PW, 'C75.2', (-6.6, 30.7)); via('GND', -6.6, 30.7)
    w('GND', 'B', PW, 'X2.2', (-7.1, 30.3), (-6.6, 30.7))
    w('GND', 'B', PW, 'R26.2', (-7.0, 31.3), (-6.6, 30.7))
    w('GND', 'B', PW, 'R22.2', 'X1.2', (-2.6, 30.0), (-2.23, 29.63), 'J3.13')
    w('GND', 'B', PW, 'J3.13', (-1.1, 28.3), (0.0, 28.6)); via('GND', 0.0, 28.6)   # on the portrait's blank cheek, not its eye
    # ---- enables: 10k/12k dividers (3.3 V -> 1.8 V) right at each OE pin
    w('OSC44_EN18', 'B', S, 'X1.1', 'R21.2', (-4.9, 31.39), (-4.9, 32.93), 'R22.1')
    w('OSC48_EN18', 'B', S, 'X2.1', 'R25.2', 'R26.1')
    # OSC48_EN18 also selects the mux input: down the left edge on B into U15.6 (S)
    w('OSC48_EN18', 'B', S, 'R25.2', (-10.5, 31.39), (-10.5, 24.1), (-5.7, 24.1), (-5.55, 23.95))


def route_left(r):
    """MCU left-column control pins -> F lanes along the left edge -> clock dividers and DAC."""
    w = r.w
    w('DAC_RST#', 'B', S, 'U1.82', (-8.85, 53.5), 'F', (-9.3, 53.5), (-9.3, 32.8), (-10.1, 32.0), (-10.1, 22.9))
    w('OSC44_EN', 'B', S, 'U1.83', (-9.45, 54.0), 'F', (-9.7, 54.0), (-9.7, 33.2), 'B', (-9.45, 32.95),
      (-5.6, 32.95), 'R21.1')
    w('OSC48_EN', 'B', S, 'U1.84', (-8.85, 54.5), 'F', (-10.1, 54.5), (-10.1, 33.75), 'B', (-10.1, 32.41), 'R25.1')
    w('DAC_INT#', 'B', S, 'U1.85', (-9.45, 55.0), 'F', (-10.5, 55.0), (-10.5, 22.4))
    w('DAC_INT#', 'F', S, (-10.3, 55.0), 'R19.1')
    r.tap('R19.2', 0.0, 0.64, layer='F')
    r.tap('R20.2', 0.0, 0.64)        # 100k reset pull-down sits on the B run under the VP filter
    r.tap('FB1.1', 0.0, -0.62)       # VP filter input from the 3.3 V plane


def route_translators(r):
    w, via, tap = r.w, r.via, r.tap
    # ---- DAC-side bundle on F.  Order (left->right) SCLK, LRCK, SDIN, SDA, SCL; 45-degree run y 24..26.68
    w('DAC_SCLK', 'F', S, (-2.2, 20.45), (-2.2, 24.0), (-4.88, 26.68), (-4.88, 33.45), (-7.05, 33.45), 'B', 'U7.13')
    w('DAC_LRCK', 'F', S, (-0.6, 21.05), (-1.8, 21.05), (-1.8, 24.0), (-4.48, 26.68), (-4.48, 34.2), (-6.4, 34.2),
      'B', (-6.4, 35.0), 'U7.12')
    w('DAC_SDIN', 'F', S, (-0.3, 22.6), (-1.4, 22.6), (-1.4, 24.0), (-4.08, 26.68), (-4.08, 34.95), (-7.8, 34.95),
      'B', 'U7.14')
    # SDA / SCL stay on F past the socket pins (B there is the socket's pin row) and drop to B in the
    # 0.84 mm gap between U8's pins and the socket's shell tab; SDA steps out round the SCL via
    w('DAC_SDA', 'F', S, (-0.05, 20.45), (0.25, 20.75), (0.25, 23.2), (-1.0, 23.2), (-1.0, 24.0), (-3.68, 26.68),
      (-3.68, 32.4), (-3.6, 32.48), (-3.6, 40.46), (-3.92, 40.78), (-3.92, 42.3), (-3.72, 42.5))
    via('DAC_SDA', -3.72, 42.5)
    w('DAC_SDA', 'B', S, (-3.72, 42.5), 'U8.3')
    w('DAC_SCL', 'F', S, (1.75, 19.7), (1.75, 23.6), (-0.6, 23.6), (-0.6, 24.0), (-3.28, 26.68), (-3.28, 41.0),
      (-3.45, 41.3))
    via('DAC_SCL', -3.45, 41.3)
    w('DAC_SCL', 'B', S, (-3.45, 41.3), 'U8.4')
    # 1.8 V pull-ups on F
    w('DAC_SDA', 'F', S, (-3.72, 42.5), 'R33.1')
    w('DAC_SCL', 'F', S, (-3.45, 41.3), (-3.15, 41.6), (-3.15, 43.95), 'R32.1')
    w('1V8_D', 'B', S, 'U8.2', (-2.0, 43.13), (-2.0, 43.92), 'F', 'R33.2')
    w('1V8_D', 'F', S, (-2.0, 43.92), 'R32.2')
    # ---- U7 (SN74AVC4T774) supplies and grounds
    w('+3V3', 'B', PW, 'U7.16', (-8.8, 37.6), 'U7.1')
    via('+3V3', -8.8, 37.6)
    w('+3V3', 'F', PW, (-8.8, 37.6), 'C78.1')
    for vx, vy in ((-7.6, 37.1), (-5.9, 37.1), (-7.6, 38.1), (-5.9, 38.1)):
        via('GND', vx, vy)
    w('GND', 'F', PW, 'C78.2', (-7.6, 38.1))
    w('GND', 'F', PW, 'C79.2', (-6.3, 36.35), (-5.9, 36.75), (-5.9, 37.1))
    w('GND', 'B', S, 'U7.2', (-8.05, 38.9), (-7.8, 38.4))
    w('GND', 'B', S, 'U7.7', (-5.55, 38.9), (-5.7, 38.4))
    w('GND', 'B', S, 'U7.8', (-5.6, 38.35))
    w('GND', 'B', S, 'U7.10', (-5.55, 36.8))
    w('GND', 'B', S, 'U7.11', (-6.05, 36.8))
    # ---- MCU-side I2S down the left edge on B (outermost = highest pin), into U7's A pins from above
    w('I2S_SDOUT', 'B', S, 'U1.88', (-10.65, 56.5), (-10.65, 40.2), (-7.55, 40.2), 'U7.3')
    w('I2S_BCLK', 'B', S, 'U1.87', (-10.3, 56.0), (-10.3, 40.55), (-7.05, 40.55), 'U7.4')
    w('I2S_LRCK', 'B', S, 'U1.86', (-9.95, 55.5), (-9.95, 40.9), (-6.55, 40.9), 'U7.5')
    # ---- I2S_OE#: via beside pin 9, 10k pull-up on F, then north (continues in route_mcu)
    w('I2S_OE#', 'B', S, 'U7.9', (-4.15, 36.85), (-4.15, 37.6), 'F', 'R30.1', (-4.75, 39.29), (-4.75, 47.0))
    tap('R30.2', 0.0, 0.64, layer='F')
    # ---- U8 (PCA9306): EN/VREF2 and GND vias under the body
    w('I2C_EN', 'B', S, 'U8.7', (-7.3, 43.45)); w('I2C_EN', 'B', S, 'U8.8', (-7.3, 43.45)); via('I2C_EN', -7.3, 43.45)
    w('I2C_EN', 'F', S, (-7.3, 43.45), 'R31.2'); w('I2C_EN', 'F', S, (-7.3, 43.45), 'C80.1')
    w('GND', 'B', S, 'U8.1', (-5.9, 43.3)); via('GND', -5.9, 43.3)
    w('GND', 'F', S, 'R10.2', (-5.9, 43.3))
    w('GND', 'F', S, 'C80.2', (-8.1, 44.4)); via('GND', -8.1, 44.4)
    # ---- I2C bus: U8 -> up the west side -> east under the MCU's bottom pins -> pins 52/53
    w('I2C_SDA', 'B', S, 'U8.6', (-9.3, 42.47), (-9.3, 47.25), (5.5, 47.25), 'U1.52')
    w('I2C_SCL', 'B', S, 'U8.5', (-9.65, 41.82), (-9.65, 47.6), (5.0, 47.6), 'U1.53')
    # ---- DAC_PWR_EN: from the MCU (route_mcu) down x -5.5 on F: R10 pull-down, R31 to EN, then B to the buck
    w('DAC_PWR_EN', 'F', S, (-5.5, 47.0), (-5.5, 46.45), 'R10.1')
    w('DAC_PWR_EN', 'F', S, (-5.5, 45.6), (-6.4, 45.6), 'R31.1')
    via('DAC_PWR_EN', -5.5, 46.45)
    w('DAC_PWR_EN', 'B', S, (-5.5, 46.45), (4.44, 46.45), 'U12.1')


def route_sd(r):
    w, via, tap = r.w, r.via, r.tap
    for net, pad, x, xe in SD_ROWS:
        y = round(r.pt(pad, net)[1], 2)
        w(net, 'B', S, pad, (SD_VX, y), 'F', (x, y))
        if net in SD_PULL:
            pr = SD_PULL[net]
            w(net, 'F', S, (x, y), pr + '.1')
            tap(pr + '.2', 0.0, -0.55 if net in ('SD_CD#', 'SD_D2') else 0.55, layer='F')
        top_net = {'SD_CLK': 'SD_CLK_M', 'SD_D1': 'SD_D1_M'}.get(net, net)
        if net in ('SD_CLK', 'SD_D1'):
            rs = 'R42' if net == 'SD_CLK' else 'R43'
            w(net, 'F', S, (x, y), rs + '.2')
            w(top_net, 'F', S, rs + '.1', *SD_UP[top_net])
        else:
            w(net, 'F', S, (x, y), *SD_UP[net])
    # socket supply / ground pins and the card decoupling
    w('+3V3', 'B', PW, 'J3.4', (SD_VX, 35.06)); via('+3V3', SD_VX, 35.06)
    w('+3V3', 'F', PW, (SD_VX, 35.06), 'C82.1')
    tap('C81.1', 0.0, -0.7, layer='F')
    w('GND', 'B', PW, 'J3.6', (SD_VX, 37.26)); via('GND', SD_VX, 37.26)
    tap('C82.2', 0.0, -0.7, layer='F')
    tap('C81.2', 0.0, -0.7, layer='F')
    w('GND', 'B', PW, 'J3.10', (-1.03, 42.7)); via('GND', -1.03, 42.7)
    w('GND', 'B', PW, 'J3.11', (7.48, 40.6)); via('GND', 7.48, 40.6)
    w('GND', 'B', PW, 'J3.12', (7.48, 27.4)); via('GND', 7.48, 27.4)


def route_buck(r):
    """2.2 V pre-regulator for the DAC LDOs.  +2V2 runs down F at x 8 to the In2 pour."""
    w, via, tap = r.w, r.via, r.tap
    w('+3V3', 'B', PW, 'U12.4', 'C9.1')
    w('+3V3', 'B', PW, 'U12.4', (2.16, 43.0)); via('+3V3', 2.16, 43.0)
    w('GND', 'B', PW, 'C9.2', (-1.03, 42.7))
    w('PRE_SW', 'B', 0.4, 'U12.3', 'L3.1')
    w('GND', 'B', PW, 'U12.2', (5.35, 44.75), (5.55, 44.95), (5.55, 45.6)); via('GND', 5.55, 45.6)
    # feedback divider on B beside FB; +2V2 sensed at the inductor along y 42.6 (below the buck, above the socket)
    w('GND', 'B', PW, 'R9.2', (1.65, 44.65)); via('GND', 1.65, 44.65)
    w('PRE_FB', 'B', S, 'U12.5', 'R9.1', 'R8.2')
    w('+2V2', 'B', S, 'L3.2', (8.6, 42.6), (-0.1, 42.6), (-0.1, 44.5), 'R8.1')
    w('+2V2', 'B', 0.4, 'L3.2', (8.7, 45.6), 'C10.1')
    via('+2V2', 8.7, 45.6)
    w('+2V2', 'F', 0.3, (8.7, 45.6), (8.7, 24.2), (8.0, 23.5), (8.0, 23.45), (8.85, 22.6)); via('+2V2', 8.85, 22.6)
    tap('C10.2', 0.0, 0.7)


def route(r):
    route_clock(r)
    route_left(r)
    route_translators(r)
    route_sd(r)
    route_buck(r)
