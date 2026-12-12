"""Audio corner: CS43131 (back, rot 180), charge pump, VA filter caps, headphone lines to the jack."""
S = 0.127      # signal
CP = 0.15      # charge pump / filter nodes squeezed between 0603 rows
PW = 0.25      # supply


def route(r):
    w = r.w
    # ---- left column: charge pump and control
    # RST/INT leave west on B under the VP filter, then rise to F at the left edge (lanes to the MCU)
    w('DAC_RST#', 'B', S, 'U3.28', (-4.55, 18.2), (-4.55, 21.7), (-10.1, 21.7), (-10.1, 22.9), 'F')
    w('DAC_INT#', 'B', S, 'U3.27', (-4.85, 17.8), (-4.85, 21.2), (-10.5, 21.2), (-10.5, 22.4), 'F')
    w('VP_DAC', 'B', CP, 'U3.26', (-5.15, 17.4), (-5.15, 19.8), 'C17.1', (-6.12, 20.6), 'F', 'C18.1')
    w('VP_DAC', 'F', PW, 'FB1.2', 'C18.1')
    w('1V8_CP', 'B', CP, 'U3.25', (-5.45, 17.0), (-5.45, 18.2), 'C67.1')
    w('FLYP_VCP', 'B', CP, 'U3.24', 'C70.1')
    w('FLYC_VCP', 'B', CP, 'U3.23', (-5.5, 16.2), (-5.5, 15.8), (-9.2, 15.8), (-9.2, 16.6), 'C70.2')
    w('FLYC_VCP', 'B', CP, (-9.2, 15.8), (-9.2, 13.4), 'C71.1')
    w('HP_DET', 'B', S, 'U3.22', (-5.0, 15.75), 'F', (-4.4, 15.2), (-0.4, 15.2), (-0.4, 13.3))
    w('VCPF_P', 'B', CP, 'U3.21', (-4.6, 15.4), (-4.75, 15.25), 'C68.1')
    w('GND', 'B', S, 'U3.30', (-3.9, 19.0), (-3.25, 18.85))
    # ---- bottom row
    w('FLYN_VCP', 'B', CP, 'U3.20', (-3.4, 14.1), (-5.9, 14.1), 'C71.2')
    w('GND', 'B', S, 'U3.19', (-3.0, 15.6))
    w('VCPF_N', 'B', CP, 'U3.18', (-2.6, 13.6), (-4.9, 13.6), (-4.9, 11.8), 'C69.1')
    w('HPREF_B', 'B', S, 'U3.17', (-2.2, 12.9), 'F', (-2.4, 12.6), (-2.4, 5.4), (-6.3, 5.4), (-6.8, 4.6), 'J1.2')
    w('HPREF_B', 'F', S, (-7.1, 4.6), 'NT2.1')
    w('HPOUT_B', 'B', S, 'U3.16', (-1.6, 13.95), 'F', (-1.6, 14.5), (-5.4, 14.5), (-5.6, 14.3), (-5.6, 12.3), (-6.7, 11.7), 'J1.3')
    w('HPOUT_A', 'B', S, 'U3.14', (-1.0, 8.6), (-0.9, 8.6), 'F', (-0.9, 7.9), 'J1.6')
    w('HPREF_A', 'B', S, 'U3.13', (-0.6, 14.2), (-0.3, 13.9), (-0.3, 7.2), (-1.9, 6.3), (-1.9, 5.65), 'F', 'NT1.1', (-0.9, 4.6), 'J1.5')
    w('FLYN_VA', 'B', CP, 'U3.11', (0.2, 13.5), 'C66.2')
    # ---- right column: VA, filter caps, digital supply and control
    w('FLYP_VA', 'B', CP, 'U3.10', (1.8, 15.4), (2.3, 14.9), (2.77, 14.4), 'C66.1')
    w('NVA', 'B', CP, 'U3.9', (2.2, 15.8), (2.6, 15.2), (6.4, 15.2), 'C65.2')
    w('NVA', 'B', CP, (4.52, 15.2), 'C64.1')
    w('GND', 'B', S, 'U3.8', (-0.1, 16.2))
    w('1V8_VA', 'B', CP, 'U3.7', (2.7, 16.6), (3.0, 16.3), 'C63.2', (5.05, 16.05), 'F', 'C62.1')
    w('1V8_VA', 'F', PW, (5.05, 16.05), (5.05, 17.1), 'C61.1')
    # VA decoupling returns straight to the DAC thermal-pad vias on F
    w('GND', 'F', PW, 'C61.2', (2.4, 17.2), (-0.6, 17.2))
    w('GND', 'F', PW, 'C62.2', (2.4, 16.05), (2.4, 17.2))
    w('FILT_N', 'B', CP, 'U3.6', (5.9, 17.0), (6.2, 17.5), 'C65.1')
    w('FILT_P', 'B', CP, 'U3.5', (2.7, 17.4), (3.0, 17.8), 'C63.1')
    w('1V8_D', 'B', CP, 'U3.4', (1.5, 17.8), (1.75, 18.05), (1.75, 18.2), 'F', 'C72.1', (0.3, 19.0), 'C74.1')
    w('1V8_D', 'F', S, (0.3, 19.0), (0.0, 19.75), (-3.0, 19.75), (-3.4, 20.15), (-3.4, 20.4))
    w('GND', 'F', PW, 'C74.2', (-1.6, 18.2))
    # SDIN stays on B above the DAC and rises between LRCK and SDA, so the F bundle needs no crossing
    w('DAC_SDIN', 'B', S, 'U3.2', (2.4, 18.6), (2.4, 22.6), (-0.3, 22.6), 'F')
    w('DAC_SCL', 'B', S, 'U3.1', (1.75, 19.0), (1.75, 19.7), 'F')
    # ---- top row
    w('DAC_SDA', 'B', S, 'U3.39', (-0.2, 20.1), (-0.05, 20.45), 'F')
    w('DAC_LRCK', 'B', S, 'U3.38', (-0.6, 21.05), 'F')
    w('MCLK', 'B', S, 'U3.37', (-1.0, 21.4), (-2.3, 21.9), 'R29.2')
    w('DAC_SCLK', 'B', S, 'U3.34', (-2.2, 20.45), 'F')
    w('GND', 'B', S, 'U3.35', (-1.8, 19.0))
    w('1V8_D', 'B', S, 'U3.31', (-3.4, 20.4), 'F', 'C73.1')
    # ---- ground stubs of the caps around the DAC (into In1)
    w('1V8_D', 'B', S, 'U15.5', (-4.6, 22.2), 'F', 'C77.1')
    for c, dx, dy in (('C17.2', -0.75, 0.0), ('C67.2', -0.75, 0.0), ('C68.2', -0.88, 0.0), ('C69.2', -1.43, 0.0),
                      ('C64.2', 0.75, 0.0), ('C18.2', 0.0, 0.6), ('C72.2', 0.0, 0.6), 
                      ('C73.2', -0.6, 0.0), ('C77.2', -0.7, 0.0)):
        r.tap(c, dx, dy)
    # DAC thermal pad: 3x3 via array into In1
    for vx in (-2.6, -1.6, -0.6):
        for vy in (16.2, 17.2, 18.2):
            r.via('GND', vx, vy)


def route_ldo(r):
    """VA and VCP LDOs under the jack, VD LDO beside the VA caps.  +2V2 arrives on an In2 pour."""
    w = r.w
    # U4: 1V8_VA
    w('+2V2', 'B', PW, 'U4.1', (-7.95, 2.3), (-7.3, 2.3), (-6.58, 2.9), 'C11.1')
    r.via('+2V2', -7.3, 2.3)
    w('+2V2', 'B', S, 'U4.3', (-10.35, 2.45)); r.via('+2V2', -10.35, 2.45)   # EN straight to the +2V2 pour
    w('GND', 'B', PW, 'U4.2', (-8.9, 2.25)); r.via('GND', -8.9, 2.25)
    w('1V8_VA', 'B', PW, 'U4.5', 'C12.1', (-6.58, 6.2), '2', (-2.6, 6.2), (-2.6, 11.4), (2.6, 11.4),
      (2.6, 15.0), (4.4, 15.0), (5.05, 15.65), (5.05, 16.05))
    r.tap('C11.2', 0.62, 0.0); r.tap('C12.2', 0.62, -0.55)
    # U5: 1V8_CP, out along the left edge to the VCP cap column
    w('+2V2', 'B', PW, 'U5.1', (-7.95, 8.6), (-7.25, 8.6), 'C13.1')
    r.via('+2V2', -7.25, 8.6)
    w('+2V2', 'B', S, 'U5.3', (-10.35, 7.0)); r.via('+2V2', -10.35, 7.0)
    w('GND', 'F', PW, 'NT2.2', (-8.5, 6.5)); r.via('GND', -8.5, 6.5)     # sleeve star point to the GND plane
    w('GND', 'B', PW, 'U5.2', (-8.9, 8.9)); r.via('GND', -8.9, 8.9)
    w('1V8_CP', 'B', PW, 'U5.5', 'C14.1')
    w('1V8_CP', 'B', 0.2, 'U5.5', (-7.95, 11.0), (-10.4, 11.0), (-10.4, 17.4), (-6.12, 17.4), (-6.12, 17.8))
    r.tap('C13.2', 0.62, 0.0); r.tap('C14.2', 0.62, 0.0)
    # U6: 1V8_D
    w('+2V2', 'B', PW, 'U6.1', 'C15.1', (3.7, 20.9)); r.via('+2V2', 3.7, 20.9)
    w('+2V2', 'B', S, 'U6.3', (4.6, 23.55), (4.6, 21.65), 'U6.1')
    w('GND', 'B', PW, 'U6.2', (6.6, 22.6)); r.via('GND', 6.6, 22.6)
    w('GND', 'B', PW, 'C15.2', (3.0, 22.58)); r.via('GND', 3.0, 22.58)
    w('1V8_D', 'B', PW, 'U6.5', (9.2, 21.65), 'C16.1', (9.0, 20.9), 'F', (9.0, 19.0), (3.2, 19.0), (2.0, 18.4), (1.75, 18.2))
    r.tap('C16.2', -0.75, 0.0)       # inboard of the USB lanes on the right edge


USB = 0.15     # USB 2.0 receptacle stubs (0.5 mm pin pitch)
USBW = 0.30    # B-side pair at 0.5 mm pitch (0.20 gap): ~93 ohm differential on JLC04161H-7628


def route_usb(r):
    """USB-C receptacle J2 -> ESD U14 (above the receptacle, not under its shell) -> up the right edge.
    Every receptacle pin escapes left into the 1.9 mm strip between the jack and J2, where it drops a via;
    the pairs, CC resistors and ESD sit on B.  VBUS runs on F along the right edge."""
    w, via = r.w, r.via
    # receptacle GND pins straight into the shell legs
    w('GND', 'F', 0.3, 'J2.A1', (3.6, 3.4))
    w('GND', 'F', 0.3, 'J2.A12', (3.6, 11.5))
    # strip vias (two columns, x 1.15 / 1.95)
    w('VBUS', 'F', 0.4, 'J2.A4', (1.95, 5.02), '2', (2.5, 5.5), (2.5, 10.3), (1.15, 10.3), (1.15, 9.92), 'F', 'J2.A9')
    w('GND', 'F', PW, 'NT1.2', (0.75, 5.65)); via('GND', 0.75, 5.65)      # HPREF_A star point to the GND plane
    w('USB_CC1', 'F', S, 'J2.A5', (1.15, 6.22), 'B', (1.5, 5.9), 'R1.1')
    w('USB_CC2', 'F', S, 'J2.B5', (1.95, 9.22), 'B', (2.1, 9.3), 'R2.1')
    r.tap('R1.2', 0.64, 0.0); r.tap('R2.2', 0.64, 0.0)
    w('USB_DN', 'F', USB, 'J2.B7', (1.95, 6.72), 'B', (1.95, 7.72), 'F', 'J2.A7')
    w('USB_DP', 'F', USB, 'J2.A6', (1.15, 7.22), 'B', (1.15, 8.22), 'F', 'J2.B6')
    # pair on B to the right edge, past the shell leg, into the ESD (DP left pins 3/4, DN right pins 1/6)
    w('USB_DN', 'B', USBW, (1.95, 7.72), (9.95, 7.72), (9.95, 12.75), (10.15, 12.95), 'U14.1', 'U14.6', (10.15, 17.6), (9.95, 17.8), (9.95, 18.4), 'F', (9.85, 18.5))
    w('USB_DP', 'B', USBW, (1.15, 8.22), (9.45, 8.22), (9.45, 12.6), (8.4, 12.6), (8.25, 12.75), 'U14.3', 'U14.4', (8.25, 17.25), (9.0, 18.0), 'F', (9.45, 18.45))
    w('GND', 'B', PW, 'U14.2', (9.2, 14.8)); via('GND', 9.2, 14.8)          # under the ESD body
    # VBUS: F trunk from the strip over the top of J2 to the right edge; ESD VBUS pin joins it
    w('VBUS', 'F', 0.4, (1.15, 9.92), (1.15, 12.9), (10.5, 12.9), (10.5, 17.15))
    w('VBUS', 'B', PW, 'U14.5', (9.2, 17.15), 'F', (10.5, 17.15))
