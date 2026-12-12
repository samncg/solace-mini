"""Solace Mini main board + end-cap board: the single source of truth.

Every part, every pin and every net is declared here. The schematic generator and
the PCB generator both read this file, so the schematic and the board cannot drift.

Pin type codes (KiCad ERC types):
  pi power_in, po power_out, p passive, b bidirectional, i input, o output,
  oc open_collector, t tri_state, nc no_connect
"""
from collections import OrderedDict, defaultdict

LIB = 'SolaceMini'          # project symbol + footprint library nickname
NC = None                   # marks an unconnected pin


class Part:
    def __init__(self, ref, value, sym, pins, conn, fp, sheet, lcsc='', mpn='', board='main', note='', dnp=False):
        self.ref, self.value, self.sym, self.pins = ref, value, sym, pins
        self.conn, self.fp, self.sheet, self.lcsc, self.mpn = conn, fp, sheet, lcsc, mpn
        self.board, self.note, self.dnp = board, note, dnp

    @property
    def fitted(self):
        """False for parts JLC does not place (test pads, bring-up pads, the hand-wired battery)."""
        return not (self.dnp or 'not assembled' in self.note or self.fp.endswith('BatteryPads_2x')
                    or self.fp.startswith('NetTie:') or self.ref in ('J5', 'J7'))  # copper-only or hand-wired


PARTS = OrderedDict()
_count = defaultdict(int)


def nextref(prefix):
    _count[prefix] += 1
    return f'{prefix}{_count[prefix]}'


def add(ref, value, sym, pins, conn, fp, sheet, **kw):
    if ref is None or ref.endswith('?'):
        ref = nextref(ref[:-1] if ref else 'U')
    assert ref not in PARTS, ref
    # every symbol pin must appear in conn (None = no connect)
    nums = [p[0] for p in pins]
    missing = [n for n in nums if n not in conn]
    extra = [n for n in conn if n not in nums]
    assert not missing and not extra, (ref, missing, extra)
    PARTS[ref] = Part(ref, value, sym, pins, conn, fp, sheet, **kw)
    return ref


# ------------------------------------------------------------ generic passives
FP_R0402 = 'Resistor_SMD:R_0402_1005Metric'
FP_C0402 = 'Capacitor_SMD:C_0402_1005Metric'
FP_C0603 = 'Capacitor_SMD:C_0603_1608Metric'
FP_C0805 = 'Capacitor_SMD:C_0805_2012Metric'
FP_FB0402 = 'Inductor_SMD:L_0402_1005Metric'

CAP_LCSC = {  # well-known JLC basic parts; anything not listed is matched by value at order time
    ('100nF', '0402'): 'C307331', ('1uF', '0402'): 'C52923', ('4.7uF', '0402'): 'C23733',
    ('10uF', '0603'): 'C19702', ('10uF', '0402'): 'C15525', ('22uF', '0603'): 'C59461', ('2.2uF', '0603'): 'C23630',
    ('4.7uF', '0603'): 'C19666', ('10nF', '0402'): 'C15195', ('33pF', '0402'): 'C1562',
    ('12pF', '0402'): 'C1547', ('22uF', '0805'): 'C45783', ('220nF', '0402'): 'C16772',
}
RES_LCSC = {
    '10k': 'C25744', '100k': 'C25741', '4.7k': 'C25900', '2.2k': 'C25879', '47k': 'C25792',
    '5.1k': 'C25905', '1k': 'C11702', '22': 'C25092', '0': 'C17168', '200k': 'C25764', '12k': 'C25752',
    '511k': 'C64042', '91k': 'C2909393', '75k': 'C25798', '33': 'C25105',
}


def R(a, b, value, sheet, note='', ref='R?', dnp=False):
    return add(ref, value, 'R', [('1', '~', 'p'), ('2', '~', 'p')], {'1': a, '2': b}, FP_R0402, sheet,
               lcsc=RES_LCSC.get(value, ''), mpn=f'{value}Ω 1% 0402', note=note, dnp=dnp)


def C(a, b, value, sheet, size='0402', note='', ref='C?', volt=''):
    fp = {'0402': FP_C0402, '0603': FP_C0603, '0805': FP_C0805}[size]
    return add(ref, value, 'C', [('1', '~', 'p'), ('2', '~', 'p')], {'1': a, '2': b}, fp, sheet,
               lcsc=CAP_LCSC.get((value, size), ''), mpn=f'{value} {volt} X5R/X7R {size}'.replace('  ', ' '), note=note)


def FB(a, b, sheet, note=''):
    return add('FB?', '600R@100MHz', 'FB', [('1', '~', 'p'), ('2', '~', 'p')], {'1': a, '2': b}, FP_FB0402, sheet,
               lcsc='C76884', mpn='BLM15AG601SN1D', note=note)


def TP(net, sheet, label, size='1.0'):
    return add('TP?', label, 'TP', [('1', '1', 'p')], {'1': net}, f'TestPoint:TestPoint_Pad_D{size}mm', sheet,
               note='test pad, not assembled')


def DECAP(net, values, sheet, gnd='GND'):
    """values: list of (value, size)"""
    return [C(net, gnd, v, sheet, size=s) for v, s in values]


# ================================================================== POWER sheet
S = 'power'
# --- USB-C receptacle (HRO TYPE-C-31-M-12, 16-pin USB 2.0)
add('J2', 'USB-C', 'USB_C_16P',
    [('A1', 'GND', 'pi'), ('A4', 'VBUS', 'p'), ('A5', 'CC1', 'b'), ('A6', 'D+', 'b'), ('A7', 'D-', 'b'),
     ('A8', 'SBU1', 'nc'), ('A9', 'VBUS', 'p'), ('A12', 'GND', 'pi'),
     ('B1', 'GND', 'pi'), ('B4', 'VBUS', 'p'), ('B5', 'CC2', 'b'), ('B6', 'D+', 'b'), ('B7', 'D-', 'b'),
     ('B8', 'SBU2', 'nc'), ('B9', 'VBUS', 'p'), ('B12', 'GND', 'pi'), ('SH', 'SHIELD', 'p')],
    {'A1': 'GND', 'A4': 'VBUS', 'A5': 'USB_CC1', 'A6': 'USB_DP', 'A7': 'USB_DN', 'A8': NC, 'A9': 'VBUS',
     'A12': 'GND', 'B1': 'GND', 'B4': 'VBUS', 'B5': 'USB_CC2', 'B6': 'USB_DP', 'B7': 'USB_DN', 'B8': NC,
     'B9': 'VBUS', 'B12': 'GND', 'SH': 'GND'},
    'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', S, lcsc='C165948', mpn='TYPE-C-31-M-12')
R('USB_CC1', 'GND', '5.1k', S, note='UFP Rd')
R('USB_CC2', 'GND', '5.1k', S, note='UFP Rd')
add('U14', 'USBLC6-2SC6', 'USBLC6',
    [('1', 'IO1', 'p'), ('2', 'GND', 'pi'), ('3', 'IO2', 'p'), ('4', 'IO2', 'p'), ('5', 'VBUS', 'pi'), ('6', 'IO1', 'p')],
    {'1': 'USB_DN', '2': 'GND', '3': 'USB_DP', '4': 'USB_DP', '5': 'VBUS', '6': 'USB_DN'},
    'Package_TO_SOT_SMD:SOT-23-6', S, lcsc='C2827654', mpn='USBLC6-2SC6 (TECH PUBLIC)',
    note='flow-through: pins 1/6 = D-, 3/4 = D+')

# --- BQ25180 charger + power path
add('U9', 'BQ25180YBGR', 'BQ25180',
    [('A1', '~{INT}', 'oc'), ('A2', 'IN', 'pi'), ('B1', 'SCL', 'i'), ('B2', 'SYS', 'po'),
     ('C1', 'SDA', 'b'), ('C2', 'BAT', 'p'), ('D1', 'TS/MR', 'b'), ('D2', 'GND', 'pi')],
    {'A1': 'CHG_INT#', 'A2': 'VBUS', 'B1': 'I2C_SCL', 'B2': 'VSYS', 'C1': 'I2C_SDA', 'C2': 'VBAT',
     'D1': 'TS_MR', 'D2': 'GND'},
    'SolaceMini:DSBGA-8_BQ25180', S, lcsc='C3682423', mpn='BQ25180YBGR')
C('VBUS', 'GND', '1uF', S, note='BQ25180 IN, >=1 uF, 25 V rated', volt='25V')
C('VSYS', 'GND', '10uF', S, size='0603', note='BQ25180 SYS >=10 uF', volt='16V')
C('VBAT', 'GND', '1uF', S, note='BQ25180 BAT >=1 uF', volt='10V')
R('TS_MR', 'GND', '10k', S, note='TS/MR: 10 k in place of the NTC (TI: no thermistor)')
R('CHG_INT#', '+3V3', '10k', S, note='INT pull-up')
# battery pads (602060 cell, wires soldered)
add('BT1', '602060 LiPo', 'BATT',
    [('1', '+', 'p'), ('2', '-', 'p')], {'1': 'VBAT', '2': 'GND'},
    'SolaceMini:BatteryPads_2x', S, mpn='602060 3.7 V 800 mAh (Shopee), wires soldered', note='not assembled by JLC')
# fuel gauge
add('U10', 'MAX17048G+T10', 'MAX17048',
    [('1', 'CTG', 'pi'), ('2', 'CELL', 'pi'), ('3', 'VDD', 'pi'), ('4', 'GND', 'pi'), ('5', '~{ALRT}', 'oc'),
     ('6', 'QSTRT', 'i'), ('7', 'SCL', 'i'), ('8', 'SDA', 'b'), ('9', 'EP', 'pi')],
    {'1': 'GND', '2': 'VBAT', '3': 'VBAT', '4': 'GND', '5': 'FG_ALRT#', '6': 'GND', '7': 'I2C_SCL',
     '8': 'I2C_SDA', '9': 'GND'},
    'SolaceMini:TDFN-8-1EP_2x2_MAX17048', S, lcsc='C2682616', mpn='MAX17048G+T10')
C('VBAT', 'GND', '1uF', S, note='MAX17048 VDD bypass')
R('FG_ALRT#', '+3V3', '10k', S, note='ALRT pull-up')
# power button: to the charger's TS/MR only
add('SW1', 'POWER', 'SW_PUSH', [('1', '1', 'p'), ('2', '2', 'p'), ('MP', 'MP', 'p')],
    {'1': 'TS_MR', '2': 'GND', 'MP': 'GND'},
    'Button_Switch_SMD:SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010', S, lcsc='C110293', mpn='SKRTLAE010',
    note='power/lock (top button). Hold 0.5 s: wake from ship mode')

# --- 3.3 V buck-boost TPS63802
add('U11', 'TPS63802DLAR', 'TPS63802',
    [('1', 'EN', 'i'), ('2', 'MODE', 'i'), ('3', 'AGND', 'pi'), ('4', 'FB', 'i'), ('5', 'PG', 'oc'),
     ('6', 'VOUT', 'po'), ('7', 'L2', 'p'), ('8', 'GND', 'pi'), ('9', 'L1', 'p'), ('10', 'VIN', 'pi')],
    {'1': 'VSYS', '2': 'GND', '3': 'GND', '4': 'BB_FB', '5': 'POR_B', '6': '+3V3', '7': 'BB_L2', '8': 'GND',
     '9': 'BB_L1', '10': 'VSYS'},
    'SolaceMini:VSON-10_3x2_TPS63802', S, lcsc='C2845237', mpn='TPS63802DLAR',
    note='EN tied to SYS: 3.3 V is on whenever the charger is out of ship mode. PG drives the MCU POR_B.')
add('L1', '0.47uH', 'L', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'BB_L1', '2': 'BB_L2'},
    'Inductor_SMD:L_1008_2520Metric', S, lcsc='C3002536', mpn='CKST252010-0.47uH/M (4.3 A sat)')
C('VSYS', 'GND', '10uF', S, size='0603', note='TPS63802 VIN', volt='16V')
C('VSYS', 'GND', '100nF', S)
C('+3V3', 'GND', '22uF', S, size='0603', note='TPS63802 VOUT', volt='10V')
C('+3V3', 'GND', '22uF', S, size='0603', note='3.3 V bulk', volt='10V')
R('+3V3', 'BB_FB', '511k', S, note='VOUT = 0.5 V x (1 + 511/91) = 3.31 V')
R('BB_FB', 'GND', '91k', S)

# --- DAC supplies: 2.2 V pre-regulator + three 1.8 V LDOs
add('U12', 'TLV62569DBVR', 'TLV62569',
    [('1', 'EN', 'i'), ('2', 'GND', 'pi'), ('3', 'SW', 'o'), ('4', 'VIN', 'pi'), ('5', 'FB', 'i')],
    {'1': 'DAC_PWR_EN', '2': 'GND', '3': 'PRE_SW', '4': '+3V3', '5': 'PRE_FB'},
    'Package_TO_SOT_SMD:SOT-23-5', S, lcsc='C141836', mpn='TLV62569DBVR')
add('L3', '2.2uH', 'L', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'PRE_SW', '2': '+2V2'},
    'SolaceMini:L_2016_HCTC201610', S, lcsc='C49190101', mpn='HCTC-201610-2R2-M')
C('+3V3', 'GND', '4.7uF', S, size='0603', note='TLV62569 VIN (fed from 3.3 V: short supply path, ~3 mW cost)', volt='10V')
C('+2V2', 'GND', '10uF', S, size='0603', note='TLV62569 VOUT', volt='10V')
R('+2V2', 'PRE_FB', '200k', S, note='VOUT = 0.6 V x (1 + 200/75) = 2.20 V')
R('PRE_FB', 'GND', '75k', S)
R('DAC_PWR_EN', 'GND', '100k', S, note='keeps DAC rails off at reset')
for uref, rail, what in (('U4', '1V8_VA', 'VA'), ('U5', '1V8_CP', 'VCP'), ('U6', '1V8_D', 'VD+VL+osc+translators')):
    add(uref, 'TPS7A2018PDBVR', 'TPS7A20',
        [('1', 'IN', 'pi'), ('2', 'GND', 'pi'), ('3', 'EN', 'i'), ('4', 'NC', 'nc'), ('5', 'OUT', 'po')],
        {'1': '+2V2', '2': 'GND', '3': '+2V2', '4': NC, '5': rail},
        'Package_TO_SOT_SMD:SOT-23-5', S, lcsc='C963430', mpn='TPS7A2018PDBVR',
        note=f'1.8 V for {what}; EN tied to IN (+2V2 exists only while DAC_PWR_EN runs the 2.2 V buck)')
    C('+2V2', 'GND', '1uF', S, note='LDO IN')
    C(rail, 'GND', '1uF', S, note='LDO OUT')
# VP: 3.3 V through a ferrite bead
FB('+3V3', 'VP_DAC', S, note='VP filter')
C('VP_DAC', 'GND', '4.7uF', S, size='0603', note='VP bulk (datasheet 4.7 uF)', volt='10V')
C('VP_DAC', 'GND', '100nF', S, note='VP (datasheet 0.1 uF)')

# --- OLED module supply: load switch
add('U13', 'TPS22919DCKR', 'TPS22919',
    [('1', 'IN', 'pi'), ('2', 'GND', 'pi'), ('3', 'ON', 'i'), ('4', 'NC', 'nc'), ('5', 'QOD', 'p'), ('6', 'VOUT', 'po')],
    {'1': '+3V3', '2': 'GND', '3': 'OLED_PWR_EN', '4': NC, '5': 'OLED_VSW', '6': 'OLED_VSW'},
    'Package_TO_SOT_SMD:SOT-363_SC-70-6', S, lcsc='C2149796', mpn='TPS22919DCKR', note='QOD tied to VOUT: quick discharge on')
C('+3V3', 'GND', '1uF', S, note='TPS22919 IN')
R('OLED_PWR_EN', 'GND', '100k', S, note='OLED off at reset')
FB('OLED_VSW', 'OLED_VCC', S, note='OLED supply filter')
C('OLED_VCC', 'GND', '10uF', S, size='0603', note='OLED module supply', volt='10V')

# ================================================================== MCU sheet
S = 'mcu'
RT_PINS = [
    ('1', 'GPIO_EMC_09', 'b'), ('2', 'GPIO_EMC_08', 'b'), ('3', 'GPIO_EMC_07', 'b'), ('4', 'GPIO_EMC_06', 'b'),
    ('5', 'NVCC_GPIO', 'pi'), ('6', 'GPIO_EMC_05', 'b'), ('7', 'GPIO_EMC_04', 'b'), ('8', 'GPIO_SD_B1_11', 'b'),
    ('9', 'GPIO_SD_B1_10', 'b'), ('10', 'GPIO_SD_B1_09', 'b'), ('11', 'GPIO_SD_B1_08', 'b'), ('12', 'GPIO_SD_B1_07', 'b'),
    ('13', 'GPIO_SD_B1_06', 'b'), ('14', 'GPIO_SD_B1_05', 'b'), ('15', 'GPIO_SD_B1_04', 'b'), ('16', 'GPIO_SD_B1_03', 'b'),
    ('17', 'GPIO_SD_B1_02', 'b'), ('18', 'VDD_SOC_IN', 'pi'), ('19', 'VSS', 'pi'), ('20', 'NVCC_GPIO', 'pi'),
    ('21', 'GPIO_SD_B1_01', 'b'), ('22', 'GPIO_SD_B1_00', 'b'), ('23', 'DCDC_IN', 'pi'), ('24', 'DCDC_GND', 'pi'),
    ('25', 'DCDC_LP', 'p'), ('26', 'DCDC_PSWITCH', 'i'), ('27', 'DCDC_IN_Q', 'pi'), ('28', 'VDD_SOC_IN', 'pi'),
    ('29', 'VSS', 'pi'), ('30', 'ONOFF', 'i'), ('31', 'POR_B', 'i'), ('32', 'TEST_MODE', 'i'),
    ('33', 'PMIC_ON_REQ', 'o'), ('34', 'VDD_SNVS_IN', 'pi'), ('35', 'VDD_SNVS_CAP', 'p'), ('36', 'RTC_XTALI', 'p'),
    ('37', 'RTC_XTALO', 'p'), ('38', 'USB_OTG1_VBUS', 'pi'), ('39', 'VSS', 'pi'), ('40', 'VDD_USB_CAP', 'p'),
    ('41', 'USB_OTG1_DN', 'b'), ('42', 'USB_OTG1_DP', 'b'), ('43', 'NGND_KEL0', 'pi'), ('44', 'VDD_HIGH_CAP', 'p'),
    ('45', 'USB_OTG1_CHD_B', 'o'), ('46', 'XTALI', 'p'), ('47', 'XTALO', 'p'), ('48', 'VDD_HIGH_IN', 'pi'),
    ('49', 'VSS', 'pi'), ('50', 'NVCC_PLL', 'p'), ('51', 'VDDA_ADC_3P3', 'pi'), ('52', 'GPIO_AD_B1_15', 'b'),
    ('53', 'GPIO_AD_B1_14', 'b'), ('54', 'GPIO_AD_B1_13', 'b'), ('55', 'GPIO_AD_B1_12', 'b'), ('56', 'GPIO_AD_B1_11', 'b'),
    ('57', 'GPIO_AD_B1_10', 'b'), ('58', 'NVCC_GPIO', 'pi'), ('59', 'VSS', 'pi'), ('60', 'GPIO_AD_B0_15', 'b'),
    ('61', 'GPIO_AD_B0_14', 'b'), ('62', 'GPIO_AD_B0_13', 'b'), ('63', 'GPIO_AD_B0_12', 'b'), ('64', 'GPIO_AD_B0_11', 'b'),
    ('65', 'GPIO_AD_B0_10', 'b'), ('66', 'GPIO_AD_B0_09', 'b'), ('67', 'GPIO_AD_B0_08', 'b'), ('68', 'GPIO_AD_B0_07', 'b'),
    ('69', 'VDD_SOC_IN', 'pi'), ('70', 'VSS', 'pi'), ('71', 'NVCC_GPIO', 'pi'), ('72', 'GPIO_AD_B0_06', 'b'),
    ('73', 'GPIO_AD_B0_05', 'b'), ('74', 'GPIO_AD_B0_04', 'b'), ('75', 'GPIO_AD_B0_03', 'b'), ('76', 'GPIO_AD_B0_02', 'b'),
    ('77', 'GPIO_AD_B0_01', 'b'), ('78', 'GPIO_AD_B0_00', 'b'), ('79', 'VSS', 'pi'), ('80', 'NVCC_GPIO', 'pi'),
    ('81', 'VDD_SOC_IN', 'pi'), ('82', 'GPIO_EMC_35', 'b'), ('83', 'GPIO_EMC_34', 'b'), ('84', 'GPIO_EMC_33', 'b'),
    ('85', 'GPIO_EMC_32', 'b'), ('86', 'GPIO_EMC_27', 'b'), ('87', 'GPIO_EMC_26', 'b'), ('88', 'GPIO_EMC_25', 'b'),
    ('89', 'GPIO_EMC_24', 'b'), ('90', 'GPIO_EMC_23', 'b'), ('91', 'VDD_SOC_IN', 'pi'), ('92', 'VSS', 'pi'),
    ('93', 'GPIO_EMC_22', 'b'), ('94', 'GPIO_EMC_21', 'b'), ('95', 'NVCC_GPIO', 'pi'), ('96', 'GPIO_EMC_20', 'b'),
    ('97', 'GPIO_EMC_19', 'b'), ('98', 'GPIO_EMC_18', 'b'), ('99', 'GPIO_EMC_17', 'b'), ('100', 'GPIO_EMC_16', 'b'),
]
RT_CONN = {
    '1': 'OLED_CS#', '2': 'BTN_BACK#', '3': 'BTN_PLAY#', '4': NC, '5': '+3V3', '6': 'ENC_B', '7': 'ENC_A',
    '8': 'QSPI_CS#', '9': 'QSPI_IO1', '10': 'QSPI_IO2', '11': 'QSPI_IO0', '12': 'QSPI_SCK_M', '13': 'QSPI_IO3',
    '14': 'SD_D1_M', '15': 'SD_D0', '16': 'SD_CLK_M', '17': 'SD_CMD', '18': 'VDD_SOC', '19': 'GND', '20': '+3V3',
    '21': 'SD_D3', '22': 'SD_D2', '23': '+3V3', '24': 'GND', '25': 'DCDC_LP', '26': 'DCDC_PSW', '27': '+3V3',
    '28': 'VDD_SOC', '29': 'GND', '30': NC, '31': 'POR_B', '32': 'GND', '33': NC, '34': '+3V3',
    '35': 'VDD_SNVS_CAP', '36': 'RTC_XI', '37': 'RTC_XO', '38': 'VBUS', '39': 'GND', '40': 'VDD_USB_CAP',
    '41': 'USB_DN', '42': 'USB_DP', '43': 'GND', '44': 'VDD_HIGH_CAP', '45': NC, '46': 'XTALI', '47': 'XTALO',
    '48': '+3V3', '49': 'GND', '50': 'NVCC_PLL', '51': '+3V3', '52': 'I2C_SDA', '53': 'I2C_SCL',
    '54': NC, '55': NC, '56': 'CHG_INT#', '57': 'FG_ALRT#', '58': '+3V3', '59': 'GND',
    '60': 'OLED_RST#', '61': 'OLED_DC', '62': 'OLED_PWR_EN', '63': 'OLED_MOSI', '64': 'ENC_SW#', '65': 'OLED_SCK',
    '66': 'SD_CD#', '67': NC, '68': 'DBG_RX', '69': 'VDD_SOC', '70': 'GND', '71': '+3V3', '72': 'DBG_TX', '73': 'I2S_OE#',
    '74': 'DAC_PWR_EN', '75': NC, '76': 'JTAG_MOD', '77': 'SWCLK', '78': 'SWDIO', '79': 'GND', '80': '+3V3',
    '81': 'VDD_SOC', '82': 'DAC_RST#', '83': 'OSC44_EN', '84': 'OSC48_EN', '85': 'DAC_INT#', '86': 'I2S_LRCK',
    '87': 'I2S_BCLK', '88': 'I2S_SDOUT', '89': NC, '90': NC, '91': 'VDD_SOC', '92': 'GND', '93': NC, '94': NC,
    '95': '+3V3', '96': NC, '97': NC, '98': NC, '99': 'BOOT1', '100': 'BOOT0',
}
add('U1', 'MIMXRT1021CAF4B', 'MIMXRT1021_LQFP100', RT_PINS, RT_CONN,
    'Package_QFP:LQFP-100_14x14mm_P0.5mm', S, lcsc='C5194830', mpn='MIMXRT1021CAF4B (LQFP-100, 400 MHz)')
# decoupling (NXP RT1050/60 HDG Table 2 pattern, checked against the MIMXRT1020-EVK schematic SPF-29856 rev B1)
DECAP('+3V3', [('22uF', '0603'), ('4.7uF', '0402'), ('220nF', '0402'), ('220nF', '0402'), ('220nF', '0402')], S)  # DCDC_IN
DECAP('VDD_SOC', [('22uF', '0603'), ('4.7uF', '0402'), ('4.7uF', '0402')] + [('220nF', '0402')] * 5, S)  # ~33 uF total
add('L2', '4.7uH', 'L', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'DCDC_LP', '2': 'VDD_SOC'},
    'SolaceMini:L_2016_WPN201610', S, lcsc='C97018', mpn='WPN201610U4R7MT (1.25 A)')
DECAP('+3V3', [('4.7uF', '0402'), ('220nF', '0402')], S)                       # VDD_HIGH_IN
DECAP('VDD_HIGH_CAP', [('4.7uF', '0402'), ('220nF', '0402')], S)
DECAP('+3V3', [('220nF', '0402')], S)                                          # VDD_SNVS_IN
DECAP('VDD_SNVS_CAP', [('220nF', '0402')], S)
DECAP('NVCC_PLL', [('220nF', '0402'), ('220nF', '0402')], S)       # EVK: 0.22 uF fitted (4.7 uF option DNP)
DECAP('VDD_USB_CAP', [('10uF', '0402'), ('220nF', '0402')], S)     # EVK: 10 uF + 0.1 uF
DECAP('+3V3', [('1uF', '0402'), ('220nF', '0402')], S)                         # VDDA_ADC_3P3
DECAP('+3V3', [('4.7uF', '0402')] + [('100nF', '0402')] * 6, S)                 # NVCC_GPIO x6
C('VBUS', 'GND', '1uF', S, note='USB_OTG1_VBUS, 10 V+ rated', volt='25V')
# DCDC_PSWITCH: >1 ms after DCDC_IN
R('+3V3', 'DCDC_PSW', '10k', S, note='PSWITCH delay: 10 k x 1 uF = 10 ms')
C('DCDC_PSW', 'GND', '1uF', S)
# POR_B: held low by TPS63802 PG until 3.3 V is in regulation, then ~10 ms RC with the internal 100 k
C('POR_B', 'GND', '100nF', S, note='POR_B delay')
R('POR_B', '+3V3', '100k', S, note='POR_B pull-up (TPS63802 PG is open drain)')
# crystals
add('Y1', '24MHz', 'XTAL_4P', [('1', '1', 'p'), ('2', 'GND', 'p'), ('3', '3', 'p'), ('4', 'GND', 'p')],
    {'1': 'XTALI', '2': 'GND', '3': 'XTALO', '4': 'GND'}, 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', S,
    lcsc='C7420738', mpn='SX32Y024000BK1T001 (20 pF, 100 ohm ESR max)')
C('XTALI', 'GND', '33pF', S, note='C0G. CL 20 pF: (33/2) + ~3 pF stray')
C('XTALO', 'GND', '33pF', S, note='C0G')
add('Y2', '32.768kHz', 'XTAL_2P', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'RTC_XI', '2': 'RTC_XO'},
    'Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm', S, lcsc='C96341', mpn='X1A0000610008 (9 pF)')
C('RTC_XI', 'GND', '12pF', S, note='C0G. CL 9 pF: (12/2) + ~3 pF stray')
C('RTC_XO', 'GND', '12pF', S, note='C0G')
# boot / debug
R('BOOT1', '+3V3', '10k', S, note='BOOT_MODE1 = 1: internal boot (mode 10)')
R('JTAG_MOD', 'GND', '4.7k', S, note='JTAG_MOD must be low (HDG Table 7)')
R('BOOT0', 'BOOT0_PAD', '1k', S, note='bridge BOOT0 pad to 3V3 pad (and BOOT1 pad to GND) for USB serial downloader (mode 01)')
TP('BOOT0_PAD', S, 'BOOT0')
TP('BOOT1', S, 'BOOT1')
TP('+3V3', S, '3V3')
TP('GND', S, 'GND')
TP('DBG_TX', S, 'TX')
TP('DBG_RX', S, 'RX')
TP('POR_B', S, 'RST')   # debugger reset: clip a wire here (J6 has no reset pin); open drain, pull low to reset
add('J6', 'SWD', 'SWD5', [('1', 'VCC', 'p'), ('2', 'SWDIO', 'b'), ('3', 'nRESET', 'b'), ('4', 'SWCLK', 'i'),
                          ('5', 'GND', 'p')],
    {'1': '+3V3', '2': 'SWDIO', '3': NC, '4': 'SWCLK', '5': 'GND'},
    'SolaceMini:SWD_Pads_1x5_P1.27', S,
    note='SWD bring-up pads (pogo pins or wires), not assembled. nRESET not wired: the pads sit inside the MCU '
         'footprint and POR_B is on the far side; recover a locked part with the USB serial downloader (BOOT pads)')
# QSPI NOR flash
add('U2', 'W25Q128JVSIQ', 'W25Q128JVS',
    [('1', '~{CS}', 'i'), ('2', 'DO(IO1)', 'b'), ('3', '~{WP}(IO2)', 'b'), ('4', 'GND', 'pi'),
     ('5', 'DI(IO0)', 'b'), ('6', 'CLK', 'i'), ('7', '~{HOLD}(IO3)', 'b'), ('8', 'VCC', 'pi')],
    {'1': 'QSPI_CS#', '2': 'QSPI_IO1', '3': 'QSPI_IO2', '4': 'GND', '5': 'QSPI_IO0', '6': 'QSPI_SCK',
     '7': 'QSPI_IO3', '8': '+3V3'},
    'Package_SO:SOIC-8_5.3x5.3mm_P1.27mm', S, lcsc='C97521', mpn='W25Q128JVSIQ')
C('+3V3', 'GND', '100nF', S, note='flash VCC')
R('QSPI_CS#', '+3V3', '10k', S, note='CS# idle high')
R('QSPI_SCK_M', 'QSPI_SCK', '22', S, note='series, at the MCU')

# ================================================================== AUDIO sheet
S = 'audio'
add('U3', 'CS43131-CNZR', 'CS43131',
    [('1', 'SCL', 'i'), ('2', 'SDIN1', 'i'), ('3', 'TSO', 'nc'), ('4', 'VD', 'pi'), ('5', 'FILT+', 'p'),
     ('6', 'FILT-', 'p'), ('7', 'VA', 'pi'), ('8', 'GNDA', 'pi'), ('9', '-VA', 'p'), ('10', 'FLYP_VA', 'p'),
     ('11', 'FLYN_VA', 'p'), ('12', 'HPINA', 'nc'), ('13', 'HPREFA', 'p'), ('14', 'HPOUTA', 'o'), ('15', 'HPINB', 'nc'),
     ('16', 'HPOUTB', 'o'), ('17', 'HPREFB', 'p'), ('18', 'VCP_FILT-', 'p'), ('19', 'GNDCP', 'pi'),
     ('20', 'FLYN_VCP', 'p'), ('21', 'VCP_FILT+', 'p'), ('22', 'HP_DETECT', 'i'), ('23', 'FLYC_VCP', 'p'),
     ('24', 'FLYP_VCP', 'p'), ('25', 'VCP', 'pi'), ('26', 'VP', 'pi'), ('27', '~{INT}', 'oc'), ('28', '~{RESET}', 'i'),
     ('29', 'DSDB/LRCK2', 'nc'), ('30', 'ADR', 'i'), ('31', 'VL', 'pi'), ('32', 'DSDCLK/SCLK2', 'nc'),
     ('33', 'CLKOUT', 'nc'), ('34', 'SCLK1', 'b'), ('35', 'GNDD', 'pi'), ('36', 'XTO', 'nc'), ('37', 'XTI/MCLK', 'i'),
     ('38', 'LRCK1', 'b'), ('39', 'SDA', 'b'), ('40', 'DSDA/SDIN2', 'nc'), ('41', 'EP', 'pi')],
    {'1': 'DAC_SCL', '2': 'DAC_SDIN', '3': NC, '4': '1V8_D', '5': 'FILT_P', '6': 'FILT_N', '7': '1V8_VA',
     '8': 'GND', '9': 'NVA', '10': 'FLYP_VA', '11': 'FLYN_VA', '12': NC, '13': 'HPREF_A', '14': 'HPOUT_A',
     '15': NC, '16': 'HPOUT_B', '17': 'HPREF_B', '18': 'VCPF_N', '19': 'GND', '20': 'FLYN_VCP',
     '21': 'VCPF_P', '22': 'HP_DET', '23': 'FLYC_VCP', '24': 'FLYP_VCP', '25': '1V8_CP', '26': 'VP_DAC',
     '27': 'DAC_INT#', '28': 'DAC_RST#', '29': NC, '30': 'GND', '31': '1V8_D', '32': NC, '33': NC,
     '34': 'DAC_SCLK', '35': 'GND', '36': NC, '37': 'MCLK', '38': 'DAC_LRCK', '39': 'DAC_SDA', '40': NC, '41': 'GND'},
    'SolaceMini:QFN-40-1EP_5x5_P0.4_EP3.5_CS43131', S, lcsc='C965907', mpn='CS43131-CNZR',
    note='ADR = 0: I2C address 0x30. Unused HPINx, SDIN2/SCLK2/LRCK2, CLKOUT, XTO, TSO left open (internal pull-downs).')
# DAC decoupling, values from DS1155F2 Fig. 2-1
C('1V8_VA', 'GND', '2.2uF', S, size='0603', note='VA', volt='10V')
C('1V8_VA', 'GND', '100nF', S, note='VA HF')
C('FILT_P', '1V8_VA', '22uF', S, size='0805', note='FILT+ to VA (datasheet 15 uF nominal; 22 uF gives ~15 uF at bias)', volt='10V')
C('NVA', 'GND', '2.2uF', S, size='0603', note='-VA', volt='10V')
C('FILT_N', 'NVA', '22uF', S, size='0805', note='FILT- to -VA (15 uF nominal)', volt='10V')
C('FLYP_VA', 'FLYN_VA', '2.2uF', S, size='0603', note='-VA flying cap', volt='10V')
C('1V8_CP', 'GND', '2.2uF', S, size='0603', note='VCP', volt='10V')
C('VCPF_P', 'GND', '2.2uF', S, size='0603', note='VCP_FILT+', volt='10V')
C('VCPF_N', 'GND', '2.2uF', S, size='0603', note='VCP_FILT-', volt='10V')
C('FLYP_VCP', 'FLYC_VCP', '2.2uF', S, size='0603', note='VCP flying cap 1', volt='10V')
C('FLYC_VCP', 'FLYN_VCP', '2.2uF', S, size='0603', note='VCP flying cap 2', volt='10V')
C('1V8_D', 'GND', '100nF', S, note='VD')
C('1V8_D', 'GND', '100nF', S, note='VL')
C('1V8_D', 'GND', '4.7uF', S, size='0603', note='1.8 V digital bulk', volt='10V')
R('DAC_INT#', '+3V3', '10k', S, note='INT is open drain in the VP (3.3 V) domain')
R('DAC_RST#', 'GND', '100k', S, note='DAC held in reset (pins high-Z) at boot')
# headphone jack PJ-342: 6 tip (L), 3 ring (R), 2 + 5 sleeve, 7 tip NC switch, 4 ring NC switch
# each channel's HPREF sense goes to the sleeve pad on its own side (pad 5 next to tip, pad 2 next to ring)
add('J1', 'PJ-342', 'JACK_PJ342',
    [('2', 'SLEEVE_A', 'p'), ('3', 'RING', 'p'), ('4', 'RING_SW', 'p'), ('5', 'SLEEVE_B', 'p'), ('6', 'TIP', 'p'), ('7', 'TIP_SW', 'p')],
    {'2': 'HPREF_B', '3': 'HPOUT_B', '4': NC, '5': 'HPREF_A', '6': 'HPOUT_A', '7': 'HP_DET'},
    'SolaceMini:PJ-342', S, lcsc='C668606', mpn='PJ-342',
    note='Tip switch is normally closed: HP_DETECT sees HPOUTA with no plug and floats with a plug. Set HPDETECT_INV.')
add('NT1', 'NetTie', 'NETTIE', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'HPREF_A', '2': 'GND'},
    'NetTie:NetTie-2_SMD_Pad0.5mm', S, note='HPREFA joins ground only at the jack sleeve (DS1155 8.3)')
add('NT2', 'NetTie', 'NETTIE', [('1', '1', 'p'), ('2', '2', 'p')], {'1': 'HPREF_B', '2': 'GND'},
    'NetTie:NetTie-2_SMD_Pad0.5mm', S, note='HPREFB joins ground only at the jack sleeve')
# master clock: two oscillators, one enabled at a time
for ref, f, lcsc, en in (('X1', '22.5792MHz', 'C5452663', 'OSC44'), ('X2', '24.576MHz', 'C5452664', 'OSC48')):
    add(ref, f, 'OSC_4P', [('1', 'OE', 'i'), ('2', 'GND', 'pi'), ('3', 'OUT', 't'), ('4', 'VDD', 'pi')],
        {'1': f'{en}_EN18', '2': 'GND', '3': f'{en}_OUT', '4': '1V8_D'},
        'SolaceMini:OSC_2520_4P', S, lcsc=lcsc, mpn=f'SX2M{f.replace("MHz","M")}20F30TNN')
    C('1V8_D', 'GND', '100nF', S, note=f'{ref} VDD')
    R(f'{en}_EN', f'{en}_EN18', '10k', S, note='3.3 V -> 1.8 V divider (top)')
    R(f'{en}_EN18', 'GND', '12k', S, note='divider bottom; also holds OE low (output off) at reset')
    R(f'{en}_OUT', f'{en}_CLK', '33', S, note='source termination at the oscillator')
    R(f'{en}_CLK', 'GND', '100k', S, note='defines the mux input whether a disabled oscillator floats or drives low')
# 2:1 clock mux: correct whatever a disabled oscillator does (tri-state or low). S follows the OSC48 enable.
add('U15', 'TP74LVC1G157S6', 'MUX2_1G157',
    [('1', 'I1', 'i'), ('2', 'GND', 'pi'), ('3', 'I0', 'i'), ('4', 'Y', 'o'), ('5', 'VCC', 'pi'), ('6', 'S', 'i')],
    {'1': 'OSC48_CLK', '2': 'GND', '3': 'OSC44_CLK', '4': 'MCLK_MUX', '5': '1V8_D', '6': 'OSC48_EN18'},
    'Package_TO_SOT_SMD:SOT-23-6', S, lcsc='C42437002', mpn='TP74LVC1G157S6 (TECH PUBLIC)',
    note='S low: Y = I0 (22.5792 MHz). S high: Y = I1 (24.576 MHz)')
C('1V8_D', 'GND', '100nF', S, note='mux VCC')
R('MCLK_MUX', 'MCLK', '22', S, note='series into XTI/MCLK')
# audio-port translator, A = MCU (3.3 V), B = DAC (1.8 V)
add('U7', 'SN74AVC4T774RGYR', 'AVC4T774',
    [('1', 'DIR1', 'i'), ('2', 'DIR2', 'i'), ('3', 'A1', 'b'), ('4', 'A2', 'b'), ('5', 'A3', 'b'), ('6', 'A4', 'b'),
     ('7', 'DIR3', 'i'), ('8', 'DIR4', 'i'), ('9', '~{OE}', 'i'), ('10', 'GND', 'pi'), ('11', 'B4', 'i'),
     ('12', 'B3', 'b'), ('13', 'B2', 'b'), ('14', 'B1', 'b'), ('15', 'VCCB', 'pi'), ('16', 'VCCA', 'pi'), ('17', 'EP', 'pi')],
    {'1': '+3V3', '2': 'GND', '3': 'I2S_SDOUT', '4': 'I2S_BCLK', '5': 'I2S_LRCK', '6': NC, '7': 'GND', '8': 'GND',
     '9': 'I2S_OE#', '10': 'GND', '11': 'GND', '12': 'DAC_LRCK', '13': 'DAC_SCLK', '14': 'DAC_SDIN', '15': '1V8_D',
     '16': '+3V3', '17': 'GND'},
    'SolaceMini:VQFN-16_3.5x4_AVC4T774', S, lcsc='C189197', mpn='SN74AVC4T774RGYR',
    note='DIR high = A to B, low = B to A. Ch1 data MCU->DAC, ch2 BCLK and ch3 LRCK DAC->MCU, ch4 unused '
         '(B4 grounded as input). Channel order chosen so the PCB lanes need no crossings.')
C('+3V3', 'GND', '100nF', S, note='VCCA')
C('1V8_D', 'GND', '100nF', S, note='VCCB')
R('I2S_OE#', '+3V3', '10k', S, note='translator off (high-Z) during boot strap sampling')
# I2C translator: side 1 = DAC 1.8 V, side 2 = 3.3 V bus. EN/VREF2 fed from DAC_PWR_EN so the
# translator is off (bus isolated) whenever the DAC rails are down.
add('U8', 'PCA9306DCTR', 'PCA9306',
    [('1', 'GND', 'pi'), ('2', 'VREF1', 'pi'), ('3', 'SCL1', 'b'), ('4', 'SDA1', 'b'), ('5', 'SDA2', 'b'),
     ('6', 'SCL2', 'b'), ('7', 'VREF2', 'p'), ('8', 'EN', 'i')],
    {'1': 'GND', '2': '1V8_D', '3': 'DAC_SDA', '4': 'DAC_SCL', '5': 'I2C_SCL', '6': 'I2C_SDA', '7': 'I2C_EN', '8': 'I2C_EN'},
    'SolaceMini:SM8_PCA9306DCT', S, lcsc='C123752', mpn='PCA9306DCTR',
    note='The two pass-gate channels are identical; SDA rides channel 3<->6 and SCL channel 4<->5 so the PCB lanes need no crossing.')
R('DAC_PWR_EN', 'I2C_EN', '200k', S, note='PCA9306 VREF2/EN bias (datasheet 200 k)')
C('I2C_EN', 'GND', '100nF', S, note='VREF2 filter')
R('DAC_SCL', '1V8_D', '4.7k', S, note='1.8 V side pull-up')
R('DAC_SDA', '1V8_D', '4.7k', S)
R('I2C_SCL', '+3V3', '2.2k', S, note='main I2C bus pull-up (DAC, charger, gauge)')
R('I2C_SDA', '+3V3', '2.2k', S)

# ================================================================== IO sheet
S = 'io'
# microSD TF-01A
add('J3', 'TF-01A', 'MICROSD',
    [('1', 'DAT2', 'b'), ('2', 'CD/DAT3', 'b'), ('3', 'CMD', 'b'), ('4', 'VDD', 'pi'), ('5', 'CLK', 'i'),
     ('6', 'VSS', 'pi'), ('7', 'DAT0', 'b'), ('8', 'DAT1', 'b'), ('9', 'CD', 'p'),
     ('10', 'SHELL', 'p'), ('11', 'SHELL', 'p'), ('12', 'SHELL', 'p'), ('13', 'SHELL', 'p')],
    {'1': 'SD_D2', '2': 'SD_D3', '3': 'SD_CMD', '4': '+3V3', '5': 'SD_CLK', '6': 'GND', '7': 'SD_D0', '8': 'SD_D1',
     '9': 'SD_CD#', '10': 'GND', '11': 'GND', '12': 'GND', '13': 'GND'},
    'SolaceMini:TF-01A', S, lcsc='C91145', mpn='TF-01A', note='CD switch closes to the shell (GND) with a card in')
C('+3V3', 'GND', '10uF', S, size='0603', note='card supply', volt='10V')
C('+3V3', 'GND', '100nF', S)
for n in ('SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3'):
    R(n, '+3V3', '47k', S, note='SD pull-up')
R('SD_CD#', '+3V3', '47k', S, note='card detect pull-up')
R('SD_CLK_M', 'SD_CLK', '22', S, note='series, at the MCU')
R('SD_D1_M', 'SD_D1', '0', S, note='isolation option: SD_B1_05 is also FLEXSPI_A_DQS')
# OLED module 7-pin header: GND VCC SCL SDA RES DC CS
add('J4', 'OLED 2.08in SH1122', 'OLED7',
    [('1', 'GND', 'pi'), ('2', 'VCC', 'pi'), ('3', 'SCL', 'i'), ('4', 'SDA', 'i'), ('5', 'RES', 'i'), ('6', 'DC', 'i'), ('7', 'CS', 'i')],
    {'1': 'GND', '2': 'OLED_VCC', '3': 'OLED_SCK', '4': 'OLED_MOSI', '5': 'OLED_RST#', '6': 'OLED_DC', '7': 'OLED_CS#'},
    'Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical', S,
    mpn='module pins solder through these holes', note='not assembled: the module is hand-soldered')
# buttons (play, back) to the MCU; power button is on the power sheet
for ref, net, what in (('SW2', 'BTN_PLAY#', 'PLAY'), ('SW3', 'BTN_BACK#', 'BACK')):
    add(ref, what, 'SW_PUSH', [('1', '1', 'p'), ('2', '2', 'p'), ('MP', 'MP', 'p')], {'1': net, '2': 'GND', 'MP': 'GND'},
        'Button_Switch_SMD:SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010', S, lcsc='C110293', mpn='SKRTLAE010')
    R(net, '+3V3', '10k', S, note='button pull-up')
    C(net, 'GND', '10nF', S, note='button debounce/ESD')
# end-cap link: 4-pin right-angle header (pins pass into the end-cap board)
add('J5', 'ENDCAP', 'CONN4', [('1', 'ENC_A', 'p'), ('2', 'ENC_B', 'p'), ('3', 'ENC_SW', 'p'), ('4', 'GND', 'p')],
    {'1': 'ENC_A_X', '2': 'ENC_B_X', '3': 'ENC_SW_X', '4': 'GND'},
    'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', S, mpn='wire link: 4 x 28 AWG silicone wire, ~30 mm',
    note='4 holes for a hand-soldered wire link to the end-cap board (a right-angle header would hit the encoder body)')
for raw, net in (('ENC_A_X', 'ENC_A'), ('ENC_B_X', 'ENC_B'), ('ENC_SW_X', 'ENC_SW#')):
    R(raw, '+3V3', '10k', S, note='encoder pull-up (Bourns PEC12R app note)')
    R(raw, net, '10k', S, note='RC filter series')
    C(net, 'GND', '10nF', S, note='RC filter: 10 k x 10 nF = 100 us')

# ================================================================== END-CAP board
S = 'endcap'
add('SW4', 'PEC12R-4220F-S0024', 'ENCODER_SW',
    [('A', 'A', 'p'), ('B', 'B', 'p'), ('C', 'C', 'p'), ('1', 'S1', 'p'), ('2', 'S2', 'p'), ('3', 'MH', 'p'), ('4', 'MH', 'p')],
    {'A': 'ENC_A_X', 'B': 'ENC_B_X', 'C': 'GND', '1': 'ENC_SW_X', '2': 'GND', '3': 'GND', '4': 'GND'},
    'SolaceMini:PEC12R', S, lcsc='C18164805', mpn='Bourns PEC12R-4220F-S0024', board='endcap')
add('J7', 'MAINBOARD', 'CONN4', [('1', 'ENC_A', 'p'), ('2', 'ENC_B', 'p'), ('3', 'ENC_SW', 'p'), ('4', 'GND', 'p')],
    {'1': 'ENC_A_X', '2': 'ENC_B_X', '3': 'ENC_SW_X', '4': 'GND'},
    'SolaceMini:WirePads_1x04_P2.54_SMD', S, board='endcap',
    mpn='wire link from the main board', note='4 SMD pads on the board back (under the encoder) for the wire link')


# ================================================================== helpers
def nets(board=None):
    n = defaultdict(list)
    for p in PARTS.values():
        if board and p.board != board:
            continue
        for pin, net in p.conn.items():
            if net is not None:
                n[net].append((p.ref, pin))
    return n


if __name__ == '__main__':
    N = nets()
    print(len(PARTS), 'parts,', len(N), 'nets')
    single = {k: v for k, v in N.items() if len(v) < 2}
    print('single-pin nets:', single)
