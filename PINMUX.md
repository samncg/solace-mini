# Solace Mini — i.MX RT1021 LQFP-100 pin map (v0.3)

**v0.3 (matches the main-board schematic and PCB):** the OLED header turned out to be mirrored (the module
sits face up, so its pin 1 is on the right). To re-route it without crossings, OLED_CS# moved to pin 1
(GPIO, software chip select), ENC_SW# to pin 64, and OLED_DC ↔ OLED_RST# swapped (pins 61/60).

**v0.2:** pins swapped during PCB routing so the traces
need no crossings — OLED_DC ↔ OLED_PWR_EN (pins 60/62), CHG_INT# ↔ FG_ALRT# (pins 56/57),
OSC44_EN ↔ OSC48_EN (83/84). I2S_OE# moved to pin 73, SD_CD# to 66, ENC_SW# to 1 and DAC_INT#
to 85. Firmware pin tables must follow this file, not v0.1.

**Sources:**
- NXP i.MX RT1020 industrial datasheet (IMXRT1020IEC Rev. 3.1, 03/2022): Fig. 52 pinout,
  Tables 1, 36, 56, 67 and 70.
- MCUXpresso SDK `devices/MIMXRT1021/drivers/fsl_iomuxc.h` and `MIMXRT1021.h` (alternate
  functions and XBAR routing).

✅ Every row below was checked by script against the schematic's pin map (design.py → KiCad netlist).

## Verdict

**Everything fits, with 12 GPIO pads to spare.** Two compromises come with the 100-pin package:

1. **No UHS-I.** The datasheet (Table 1, note 1) says SD is **3.3 V only** on the LQFP-100; only the
   LQFP-144 supports 1.8 V SD signalling. In the 100-pin package the SD pads run from NVCC_GPIO, and
   the GPIO_SD_B0 bank isn't bonded out at all.
   - The card runs in **high-speed mode: 50 MHz × 4 bits = 25 MB/s on the bus**, about 15–20 MB/s
     in practice.
   - The TPS2116 SD rail mux is no longer needed.
2. **SD and boot flash share the GPIO_SD_B1 bank.**
   - The SD card uses **uSDHC2** on SD_B1_00–05 (4-bit). This is NXP's own "boot through SD2"
     allocation (Table 74).
   - The QSPI flash uses **FlexSPI port A** on SD_B1_06–11.
   - The one overlap is **SD_B1_05**, which is both USDHC2_DATA1 and FLEXSPI_A_DQS. So FlexSPI runs
     **without DQS loopback** (MCR0.RXCLKSRC = 0), which caps it at **60 MHz SDR**
     (Table 36): about 30 MB/s quad read. That is fine for boot and cached code execution from flash;
     put the decoders and interrupt handlers in ITCM.
   - 🔍 **Boot-ROM risk:** for the first read of the flash's config block, the ROM may run the DQS
     pad as a loopback output. That pin is also the SD card's DAT1, which the card doesn't drive
     while idle, so it should be harmless. Fit a 0 Ω/22 Ω series resistor in the card's DAT1 line so
     the two can be isolated during bring-up, and check this on the EVK first.

The LQFP-144 would bring back UHS-I and the DQS pin, but at 22 mm across its leads it would need
a stick about 30+ mm wide. Not recommended.

## Pin assignments

| Pin | Pad | Function (ALT) | Net | Notes |
|---|---|---|---|---|
| 22 | GPIO_SD_B1_00 | USDHC2_DATA2 | SD_D2 | |
| 21 | GPIO_SD_B1_01 | USDHC2_DATA3 | SD_D3 | |
| 17 | GPIO_SD_B1_02 | USDHC2_CMD | SD_CMD | |
| 16 | GPIO_SD_B1_03 | USDHC2_CLK | SD_CLK | Series 22–33 Ω near the MCU |
| 15 | GPIO_SD_B1_04 | USDHC2_DATA0 | SD_D0 | |
| 14 | GPIO_SD_B1_05 | USDHC2_DATA1 | SD_D1 | = FLEXSPI_A_DQS, left unused by FlexSPI. 0 Ω isolation option. |
| 13 | GPIO_SD_B1_06 | FLEXSPI_A_DATA03 | QSPI_IO3 | |
| 12 | GPIO_SD_B1_07 | FLEXSPI_A_SCLK | QSPI_SCK | |
| 11 | GPIO_SD_B1_08 | FLEXSPI_A_DATA00 | QSPI_IO0 | |
| 10 | GPIO_SD_B1_09 | FLEXSPI_A_DATA02 | QSPI_IO2 | |
| 9 | GPIO_SD_B1_10 | FLEXSPI_A_DATA01 | QSPI_IO1 | |
| 8 | GPIO_SD_B1_11 | FLEXSPI_A_SS0_B | QSPI_CS# | |
| 66 | GPIO_AD_B0_09 | GPIO1_IO09 | SD_CD# | Card-detect switch on the socket |
| 87 | GPIO_EMC_26 | SAI1_TX_BCLK (slave input) | I2S_BCLK | From the CS43131 (clock master). BT_CFG[8]: must be low at reset. |
| 86 | GPIO_EMC_27 | SAI1_TX_SYNC (slave input) | I2S_LRCK | BT_CFG[9]: must be low at reset |
| 88 | GPIO_EMC_25 | SAI1_TX_DATA00 | I2S_SDOUT | BT_CFG[7] |
| 53 | GPIO_AD_B1_14 | LPI2C1_SCL | I2C_SCL | DAC, BQ25180, MAX17048. 2.2 kΩ pull-ups. |
| 52 | GPIO_AD_B1_15 | LPI2C1_SDA | I2C_SDA | |
| 65 | GPIO_AD_B0_10 | LPSPI1_SCK | OLED_SCK | |
| 63 | GPIO_AD_B0_12 | LPSPI1_SDO | OLED_MOSI | |
| 64 | GPIO_AD_B0_11 | GPIO1_IO11 | ENC_SW# | Knob push: Volume/Scroll mode switch (10 k pull-up, 10 k + 10 nF RC on the main board) |
| 60 | GPIO_AD_B0_15 | GPIO1_IO15 | OLED_RST# | Hold low, then high once, after the module's supply comes up |
| 61 | GPIO_AD_B0_14 | GPIO1_IO14 | OLED_DC | |
| 62 | GPIO_AD_B0_13 | GPIO1_IO13 | OLED_PWR_EN | Enables the TPS22919 load switch that powers the OLED module; pull-down so it's off at reset. Drive the module's SPI, RES, DC and CS lines low while it's off, so they don't back-power it. |
| 7 | GPIO_EMC_04 | XBAR1_INOUT04 → ENC1_PHASE_A | ENC_A | XBAR output 66 confirmed in MIMXRT1021.h |
| 6 | GPIO_EMC_05 | XBAR1_INOUT05 → ENC1_PHASE_B | ENC_B | XBAR output 67. Fallback: decode with GPIO interrupts. |
| 73 | GPIO_AD_B0_05 | GPIO1_IO05 | I2S_OE# | Output enable for the SN74AVC4T774 audio translator; 10 k pull-up so it stays off (high-Z) during boot sampling. The power button no longer needs a GPIO: it goes to the BQ25180's TS/MR pin, and presses arrive on CHG_INT#. |
| 3 | GPIO_EMC_07 | GPIO2_IO07 | BTN_PLAY# | Play / Select |
| 2 | GPIO_EMC_08 | GPIO2_IO08 | BTN_BACK# | |
| 1 | GPIO_EMC_09 | GPIO2_IO09 | OLED_CS# | Chip select driven as a GPIO (LPSPI1 runs with no hardware PCS). The module needs CS low during a transfer; it must not float. |
| 83 | GPIO_EMC_34 | GPIO | OSC44_EN | 22.5792 MHz oscillator enable, through a 10 k / 12 k divider to 1.8 V logic (the divider also holds it off at reset) |
| 84 | GPIO_EMC_33 | GPIO | OSC48_EN | 24.576 MHz oscillator enable, same divider |
| 74 | GPIO_AD_B0_04 | GPIO | DAC_PWR_EN | Enables the 2.2 V pre-regulator (TLV62569) and the DAC's three 1.8 V LDOs; pull-down. Turned on after VP (3.3 V) and before DAC_RST# is released. |
| 82 | GPIO_EMC_35 | GPIO | DAC_RST# | Pull-down: keeps the DAC in reset (pins high-Z) during boot sampling. The DAC's RESET pin is in its 3.3 V (VP) domain, so it connects directly. |
| 85 | GPIO_EMC_32 | GPIO | DAC_INT# | Also headphone detect. Open-drain in the DAC's VP domain, pulled up to 3.3 V. |
| 56 | GPIO_AD_B1_11 | GPIO | CHG_INT# | BQ25180: charge events and power-button presses (WAKE1 at 0.3 s, WAKE2 at 2 s) |
| 57 | GPIO_AD_B1_10 | GPIO | FG_ALRT# | MAX17048 |
| 72 | GPIO_AD_B0_06 | LPUART1_TX | DBG_TX | Test pad (debug console) |
| 68 | GPIO_AD_B0_07 | LPUART1_RX | DBG_RX | Test pad |
| 78 | GPIO_AD_B0_00 | JTAG_TMS / SWDIO | SWDIO | Tag-Connect TC2030 |
| 77 | GPIO_AD_B0_01 | JTAG_TCK / SWCLK | SWCLK | Tag-Connect |
| 100 | GPIO_EMC_16 | BOOT_MODE0 | BOOT0 | Internal 100 k pull-down. Test pad to 3.3 V (through 1 k) for recovery mode 01. |
| 99 | GPIO_EMC_17 | BOOT_MODE1 | BOOT1 | 10 k pull-up → mode 10 "internal boot" (FlexSPI NOR, all BT_CFG = 0). Recovery: test pad to GND, together with BOOT_MODE0's pad to 3.3 V → mode 01, the **USB serial downloader** ✅. Never blow BT_FUSE_SEL. |
| 41 / 42 | USB_OTG1_DN / DP | USB HS | USB_D− / D+ | 90 Ω differential pair, USBLC6-2 at the connector |
| 38 | USB_OTG1_VBUS | — | VBUS | Through a resistor, per the EVK |
| 46 / 47 | XTALI / XTALO | — | 24 MHz crystal | |
| 36 / 37 | RTC_XTALI / RTC_XTALO | — | 32.768 kHz crystal | |
| 31 | POR_B | — | POR_B | Held low by the TPS63802 power-good (open drain) until 3.3 V is up; 100 k pull-up, 100 nF delay; also on the SWD pads |
| 30 | ONOFF | — | — | Unused (the BQ25180 handles power-on) |

## Spare pads (12 GPIO)

| Pads | Notes |
|---|---|
| GPIO_EMC_06 (pin 4) | Free; good for a 4th button in a later revision. |
| GPIO_AD_B1_12, _13 (pins 55, 54) | Free. |
| GPIO_AD_B0_03 (pin 75) | JTAG_TDI, unused with SWD. Can be SAI1_MCLK. |
| GPIO_AD_B0_08 (pin 67) | LPI2C3_SCL; a separate DAC I2C bus would also need AD_B0_09, now SD_CD#. |
| GPIO_EMC_18 … _24 (7 pads) | Boot-config straps (BT_CFG0–6), left unconnected so they read 0 at reset. |

Also unconnected: ONOFF (30), PMIC_ON_REQ (33), USB_OTG1_CHD_B (45).

## Boot-strap rules (for the schematic)
- BT_CFG[9:0] = EMC_18…EMC_27 must read **0** at reset. They have internal 100 k pull-downs.
  Anything connected to them must be high-Z or low at reset: the DAC is held in reset and the
  oscillators are disabled by pull-downs.
- Production option: blow the BT_FUSE_SEL fuse so the straps are ignored. Do this only after
  bring-up is stable.

## Supplies (LQFP-100)
| Pins | Supply |
|---|---|
| 23, 27 | DCDC_IN / DCDC_IN_Q (3.3 V) |
| 24 | DCDC_GND |
| 25 | DCDC_LP: to the inductor, then out to VDD_SOC_IN (18, 28, 69, 81, 91) with its caps |
| 26 | DCDC_PSWITCH: to DCDC_IN |
| 5, 20, 58, 71, 80, 95 | NVCC_GPIO (3.3 V) |
| 48 | VDD_HIGH_IN (3.3 V) |
| 44 | VDD_HIGH_CAP |
| 50 | NVCC_PLL |
| 34 | VDD_SNVS_IN |
| 35 | VDD_SNVS_CAP |
| 40 | VDD_USB_CAP |
| 51 | VDDA_ADC_3P3 |
| 43 | NGND_KEL0 |
| 19, 29, 39, 49, 59, 70, 79, 92 | VSS |

🔍 Take the decoupling values and the DCDC inductor from the RT1020 hardware development guide
or the EVK schematic.
