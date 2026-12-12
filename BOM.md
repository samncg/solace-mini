# Solace Mini — Parts selection (BOM v0.4)

**v0.4:** the schematic and PCBs are done. The order-ready BOM and placement files, one row per
fitted part with its LCSC number, are generated from the schematic into
`hardware/fab/main/solace_main_bom.csv` and `hardware/fab/endcap/solace_endcap_bom.csv`.
Those files are the source of truth for ordering; this page explains the choices.

Stock and prices were checked on 2026-12-12 against the JLCPCB parts library and LCSC.
Prices are in USD at 1–10 pcs, converted at about RM4.3 per USD.

- **JLC** = in JLC's assembly stock.
- **LCSC** = in LCSC stock; use JLC's "pre-order from LCSC" to add it to your JLC parts library
  before ordering assembly.
- **Not stocked** = not stocked at either JLC or LCSC, so it has to be sourced elsewhere.
- Every part below is a JLC **extended** part, which costs a $3 setup fee per unique part per
  order, except where marked *basic*.

Status: ✅ chosen · 🟡 needs a decision · 🔍 confirm in the datasheet

---

## 1. MCU — decided: i.MX RT1021, LQFP-100 ✅

**Chosen part: MIMXRT1021CAF4B (C5194830), LQFP-100.** The LQFP-144 (C5119758) is better
stocked, but at 22 mm across its leads it's too wide for the ~22 mm main board. The LQFP-100's
stock is thin (28 at JLC/LCSC plus about 80 from other suppliers), so recheck before ordering.
The 500 MHz consumer-grade part MIMXRT1021DAF5B (C5194828) is a drop-in alternative.

The comparison below is kept for the record.

**Finding:** the STM32U5A5 is **not in JLC stock**. At LCSC, only the LQFP100 non-SMPS part
(STM32U5A5VJT6) is in stock: 90 pcs at about **$22.90 (≈ RM98)**. That alone uses a third of the
budget. The other U5 parts with built-in USB high-speed (U595/U599/U5A9) are not stocked either.

| Option | Part (LCSC #) | Stock | Price | USB | SD | Notes |
|---|---|---|---|---|---|---|
| **A. NXP i.MX RT1021** | MIMXRT1021CAG4B (C5119758), LQFP-144 20×20 | JLC/LCSC 801 | $5.4–6.3 | HS 480 Mbps, on-chip PHY | UHS-I on the LQFP-144 only. The chosen LQFP-100 is 3.3 V only (~20 MB/s); see PINMUX.md. | Cortex-M7 400 MHz, 256 KB RAM, no internal flash (add a QSPI NOR). Higher current than the U5 (numbers not yet confirmed). LQFP-100 version: MIMXRT1021CAF4B (C5194830), 28 in stock + 82 from other suppliers, $6.5–7.6. |
| **B. STM32U5A5VJT6** | C22455480, LQFP-100 14×14 | LCSC 90 | $22.9 | HS, on-chip PHY | 3.3 V mode (~20 MB/s). No UHS-I translator found at JLC/LCSC (IP4856 and ST6G3244 not stocked). | Best battery life and keeps the STM32 plan, but ≈ RM60 over the MCU budget. |
| **C. STM32U575VGT6** | C5270988, LQFP-100 | JLC 809 | $5.5–7.3 | **Full-speed only (~1 MB/s)** | 3.3 V mode | Cheapest and lowest power, but slow USB transfers: you'd load music by taking the card out. USB DAC limited to 24/96. |

**Recommendation: A (i.MX RT1021).** It's the only option that meets everything you've asked for at
once: JLC stock, fast USB, UHS-I and the budget. The costs are a different toolchain
(NXP MCUXpresso, whose SDK includes ready-made examples for USB mass storage on SD, USB audio and
the SAI audio interface) and somewhat higher power draw.

### 1.1 RT1021 power check (NXP AN12204 Rev. 1, measured on the RT1020 EVK)

Typical silicon at 25 °C. All rails at 3.3 V. Total = DCDC_IN (core) + VDD_HIGH_IN (analog/PLLs).

| Mode | Core clock | Total current | Power |
|---|---|---|---|
| Overdrive run, CoreMark | 500 MHz | 57.1 + 14.0 = **71 mA** | 235 mW |
| Full-speed run, CoreMark | 396 MHz | 39.3 + 14.0 = **53 mA** | 176 mW |
| **Low-speed run, CoreMark** | **132 MHz** | 14.7 + 5.7 = **20 mA** | 67 mW |
| Low-power run, CoreMark | 24 MHz | 2.6 + 0.4 = **3 mA** | 10 mW |
| System idle (WFI, peripherals on) | — | 4.5 + 5.6 = **10 mA** | 33 mW |
| Low-power idle | — | 1.0 + 0.3 = **1.4 mA** | 5 mW |
| Suspend (RAM kept) | — | **0.3 mA** | 1 mW |

**How playback would run:** the core runs at 132 MHz. FLAC decoding takes only a fraction of
that, even at 24/192, so the core spends most of each cycle in WFI (idle) while DMA feeds the SAI.
That gives an estimate of **~11–14 mA for the MCU**. Running everything at 396 MHz would cost
about 53 mA, so the firmware must scale the clock down. Low-power run at 24 MHz powers down the
high-speed peripherals (likely including uSDHC), so it can't be used during playback.

**Whole player during wired playback, screen off:**

| | RT1021 | STM32U5A5VJT6 (in-stock part has no SMPS) |
|---|---|---|
| MCU | ~12 mA (from the table above) | ~5–8 mA (estimate, not measured) |
| CS43131 | ~10–16 mA (datasheet, via the 2.2 V pre-regulator; see SPEC §2.7) | same |
| One audio oscillator | ~3–6 mA (datasheet max 10 mA) | same |
| Fuel gauge, regulators, SD idle | ~3–4 mA | same |
| **Total** | **~28–38 mA → ~18–28 h** | **~21–34 mA → ~21–38 h** |

Hours are for the chosen 602060 cell at 700–800 mAh (800 mAh listed).

**Conclusion:** the RT1021 roughly doubles the MCU's share, but the whole player uses only about
15–20 % more, because the DAC and oscillator dominate. The **screen** matters far more: the OLED's
module costs ~17–28 mA from the battery for a typical dark UI (estimate from the panel datasheet, SPEC §2.5). Screen timeout is the
biggest battery-life lever.

Parts that come with each option:

| For option | Part | LCSC # | Stock | Price |
|---|---|---|---|---|
| A | W25Q128JVSIQ 16 MB QSPI NOR (firmware + fonts), *basic* | C97521 | 69k | $2.2–2.6 |
| A | 24 MHz crystal 3225 (SX32Y024000BK1T001) | C7420738 | 57k | $0.07 |
| ~~A~~ | ~~TPS2116DRLR SD I/O rail mux~~: **dropped**. SD on the LQFP-100 is 3.3 V only (see PINMUX.md). | C3235557 | — | — |
| B | 16 MHz HSE crystal 3225 (TAXM16M4RFBCCT2T) | C133336 | 109k | $0.08 |
| A, B, C | 32.768 kHz crystal 2012 (X1A0000610008) | C96341 | 15k | $0.25 |

## 2. Audio ✅

| Part | LCSC # | Stock | Price | Notes |
|---|---|---|---|---|
| **CS43131-CNZR** DAC + headphone amp, QFN-40 5×5 | C965907 | LCSC 77, other suppliers 2.5k+ | $5.6 | Not in JLC stock; pre-order from LCSC. (JLC only stocks the WLCSP version, C1554754, 22 pcs; avoid it, since the 0.4 mm ball pitch needs via-in-pad.) |
| 22.5792 MHz oscillator, 2520, 1.62–3.63 V (SCTF SX2M22.5792M20F30TNN) | C5452663 | LCSC 1.3k | $0.39 | Runs from the 1.8 V clean rail |
| 24.576 MHz oscillator, 2520 (SCTF SX2M24.576M20F30TNN) | C5452664 | LCSC 3.1k | $0.41 | Same family as the 22.5792 MHz one |
| TPS7A2018PDBVR 1.8 V low-noise LDO ×**3** (VA; VCP; VD + VL + oscillators) | C963430 | 33k | $0.26 | ~7 µVrms noise |
| SN74AVC4T774RGYR 4-bit translator, 1.8 V ↔ 3.3 V (audio data lines) | C189197 | LCSC 6.7k | $0.69 | QFN-16 3.5 × 4 mm. Each line has its own direction. |
| PCA9306DCTR I2C translator (DAC's I2C at 1.8 V) | C123752 | LCSC 69k | $0.38 | VSSOP-8 |
| ~~PJ-313D 3.5 mm jack~~: **dropped**. Its footprint has only 3 contacts (tip, ring, sleeve) and no detect switch. | C668608 | — | — | |
| ✅ PJ-342 3.5 mm jack with detect switch, SMD | C668606 | 72k | $0.18 | 6 contacts; chosen and placed on the main board front. The other candidate was the PJ-327A (C668605). |

✅ Rail plan confirmed from the CS43131 datasheet (DS1155F2): VA, VCP, VD and VL are 1.66–1.94 V; VP is 3.0–5.25 V and comes from the 3.3 V rail. Currents and power-up order are in SPEC §2.2.

## 3. Power ✅

| Part | LCSC # | Stock | Price | Notes |
|---|---|---|---|---|
| BQ25180YBGR charger, power path, ship mode | C3682423 | JLC 8.4k | $1.87 | DSBGA-8, all perimeter balls, so no via-in-pad needed |
| MAX17048G+T10 fuel gauge | C2682616 | JLC 49k | $1.95 | |
| TPS63802DLAR 3.3 V buck-boost | C2845237 | JLC 33k | $0.92 | |
| ~~TPS7A2033PDBVR 3.3 V LDO~~: **dropped**. The DAC's I/O is 1.8 V, and VP (~30 µA) takes the 3.3 V rail through an RC filter. | C2862740 | — | — | |
| **TLV62569DBVR** 2.2 V buck pre-regulator for the DAC LDOs | C141836 | LCSC 281k | $0.07 | SOT-23-5, 1.5 MHz, PFM at light load. Feedback divider set to 2.2 V (e.g. 200 k / 75 k). Plus a 2.2 µH inductor (pick a JLC basic part). Saves ~3–4 h on the 602060 cell (SPEC §2.7). |
| ~~TPS61040DBVR OLED boost~~: **dropped**. The OLED module makes its own 12 V. | C7722 | — | — | |
| **TPS22919DCKR** load switch for the OLED module (3.3 V, 1.5 A, controlled turn-on) | C2149796 | 23k | $0.12 | SC-70-6. Plus a ferrite bead and 10 µF at the module's supply. |
| ✅ **LiPo pouch 602060**, 6.0 × 20 × 60 mm, 800 mAh listed (~700–800 expected), with protection board | Shopee, local Malaysian seller (Taobao sellers don't ship batteries abroad) | not stocked at JLC/LCSC | ~RM17 | Sets the 20.5 mm case depth (SPEC §4). Measure the real cell before fixing the depth. Alternative from the same seller: 802060 (8 × 20 × 60 mm, 1000 mAh listed) with a ~22.5 mm case. |
| Battery connector, SH 1.0 mm 2-pin horizontal (ZX-SH1.0-2PWT) | C7430444 | JLC 12k | $0.05 | 🔍 Match the cell's actual plug (often JST PH 2.0) once it arrives, or use solder pads. |

## 4. USB and storage ✅

| Part | LCSC # | Stock | Price | Notes |
|---|---|---|---|---|
| USB-C 16-pin receptacle (TYPE-C-31-M-12) | C165948 | JLC 202k | $0.19 | 5.1 kΩ CC pull-downs |
| USBLC6-2SC6 ESD protection | C7519 (ST) | LCSC 40 | $0.17 | Genuine ST part, but almost out. Same pinout and higher stock: UMW C2687116 (135k, $0.05) or TECH PUBLIC C2827654 (170k, $0.05). |
| microSD push-push socket, 1.85 mm (TF-01A) | C91145 | JLC 91k | $0.19 | Lower-profile alternative: ST11S008V4HR2000 (C3177044, 1.25 mm, $0.65) |

## 5. Display ✅

| Part | Source | Notes |
|---|---|---|
| **2.08" 256×64 SH1122 OLED module**, white, 7-pin 2.54 mm header | Taobao ("2.08寸OLED显示屏模块 分辨率256*64驱动SH1122 7针SPI接口16灰阶", option "7针白光1122焊针"), ¥47 ≈ RM28 | Module 75.50 × 19.35 mm, 3.3 V, 4-wire SPI, 12 V boost on board. Same glass as the ER-OLED2.08-2 (display area 53.18 × 14.78 mm). 🔍 Thickness and drawing to confirm. Order 2–3: one for the EVK. |
| ~~ER-OLED2.08-2W bare panel~~ and ~~FH34SRJ connector~~: **dropped**. The panel's FPC is 24-pin 0.7 mm with no stocked connector, so the module was chosen instead. | — | |

With the 19.35 mm-wide module, the stick stays about **24–26 mm wide**, but it grows to ~113–115 mm long.

## 6. Controls ✅

| Part | LCSC # | Stock | Price | Notes |
|---|---|---|---|---|
| Alps SKRTLAE010 side-push tactile switch ×3 (power, play/select, back) | C110293 | JLC 19k | $0.14 | 4.5 × 3.4 mm, mounted on the board edge, pressed through the side wall. The power button goes to the BQ25180's TS/MR pin (10 k to GND). |
| Bourns PEC12R-4220F-S0024 encoder with push, 24 detents | C18164805 | 🔍 check before ordering | $2.91 | Vertical shaft, on the **end-cap board** (20 × 16 mm, 2 layers) at right angles to the main board. Through-hole: JLC places it with THT assembly, or solder it by hand. Joined to the main board by a 4-wire link (28 AWG), not a header. |

## 7. Passives and small parts ✅
- All passives have LCSC numbers in the generated BOM, JLC basic parts where one exists. Values
  without a basic part: 511 k (C64042), 91 k (C2909393), 75 k (C25798), the buck-boost and
  pre-regulator feedback dividers.
- Not assembled by JLC: test pads, the SWD pads, the battery pads (the cell's wires are soldered by
  hand), the end-cap wire link (J5/J7) and the two net ties (copper only).
- No separate ESD diodes on the buttons or the jack in v1; the USB lines have the USBLC6-2.

## 8. Cost roll-up (per unit, 10-unit batch, RM) with option A

| Block | RM |
|---|---|
| MCU + flash + crystals | ~36 |
| CS43131 + oscillators + 3 LDOs + translators + jack (incl. their setup fees) | ~38 |
| Power (charger, gauge, buck-boost, 2.2 V buck, OLED load switch) | ~21 |
| USB-C, microSD, ESD, buttons, encoder | ~19 |
| OLED module incl. shipping (estimate) | 30–35 |
| LiPo (602060) | ~17 |
| Passives and other small parts | ~10 |
| PCB (4 layers) + JLC assembly, incl. ~20 extended-part fees spread over 10 units | 60–90 |
| Case print (front shell, lid, knob, collar, 3 caps, ~13 cm³ total), 2× M2×5 countersunk screws, 2× M2 heat-set inserts | 30–50 |
| **Total, option A (chosen)** | **≈ 263–320** |
| Total, option B (STM32U5A5) | ≈ 317–382 |
| Total, option C (STM32U575) | ≈ 247–312 |
