# Solace Mini — Specification (v0.9, draft)

A pocket "stick" digital audio player for IEMs. It plays lossless music from microSD to a
3.5 mm jack, has a 256×64 grayscale OLED, a volume knob on the top end and a few side buttons,
and lives in a 3D-printed case. The stick form factor takes after players like the Snowsky
Echo Nano, but the case design is our own. It is wired-only: no Bluetooth in v1.

Exact parts, LCSC numbers, stock and cost are in **[BOM.md](BOM.md)**.

Status legend: ✅ decided · 🟡 proposed, needs confirmation · ❓ open · 🔍 to verify from datasheet

### Changes from v0.8 (schematic review, 2026-12-12)
- **Bug fixed: the OLED header was mirrored.** The module sits face up on the board, so its pin 1
  (GND) lands on the right-hand hole, not the left. As built, the module's GND and VCC would have
  been wired to the CS and DC lines. J4 is turned round and the display lines are re-routed;
  OLED_CS# moved to MCU pin 1, ENC_SW# to pin 64, OLED_DC/OLED_RST# swapped (PINMUX.md v0.3).
- **Whole schematic re-checked against datasheets:** RT1021 power, boot and peripheral pins,
  CS43131 pins, supply domains, capacitors and power-up order, BQ25180, MAX17048, TPS63802,
  TLV62569, TPS7A20, TPS22919, SN74AVC4T774, PCA9306, USBLC6, I2C addresses (0x30 DAC,
  0x36 gauge, 0x6A charger). No other errors found.
- **Clock mux and flash confirmed** from their datasheets. The TP74LVC1G157S6 (made by TECH PUBLIC,
  not 3PEAK as the BOM said) has the standard pinout, select low = I0, 12.5 ns at 1.8 V. The
  W25Q128JVSIQ ships with QE = 1 fixed, so WP/HOLD are always IO2/IO3 and need no pull-ups.
- **Pre-order fixes:** the USB pair is resized to about 95 Ω differential (0.25 mm traces,
  0.15 mm gap, from a field solve on the JLC04161H-7628 stack-up). A reset test pad, TP7 (POR_B),
  is added for debuggers, since the SWD pads have no reset pin. The oscillator enable threshold
  (VIH 0.7·Vdd) is confirmed, so the 10 k / 12 k divider is right.
- **White boards with artwork:** both boards use white solder mask with black silkscreen. The front of
  the main board carries the portrait drawing above the jack and "Solace Mini" / "ncgg.dev" beside the
  oscillators, under the display module (`hardware/gen/art.py`).
- **3-up assembly panel:** JLC's double-sided (standard) PCBA needs at least 70 × 70 mm, so the main
  board is ordered as a panel. `hardware/gen/panel.py` puts 3 boards in an 88 × 106.3 mm frame with
  mouse-bite tabs, fiducials and tooling holes. Ordering notes are in `hardware/fab/README.md`.
- **MCU power capacitors checked against the MIMXRT1020-EVK schematic.** VDD_USB_CAP goes from
  4.7 µF to 10 µF and NVCC_PLL from 1 µF + 220 nF to 2 × 220 nF, to match the EVK. Everything
  else (VDD_HIGH_CAP, VDD_SNVS_CAP, DC-DC inductor, PSWITCH delay, VBUS) already matched.

### Changes from v0.7 (printed case, 2026-12-12)
- **Case designed:** seven printed parts (front shell, back lid, knob, accent collar, three
  button caps), generated from the board's part positions by `hardware/case/gen_case.py`, with a
  fit check that finds 0 collisions. See `hardware/case/README.md`. Body 102.2 × 25 × 20.5 mm,
  **115.2 mm long with the knob** (§4).
- **The microSD socket moved 1.2 mm inward on the board.** At its old position the socket's metal
  front (14.5 mm long body, per the TF-01A drawing) stuck 0.5 mm out of the case. It now ends
  0.73 mm inside the outer wall, and the latched card sticks out 1.9 mm. Around it, the DAC's I2C
  pair now runs on the front layer past the socket pins, U8 moved 0.4 mm, and R22 and R39 moved.
- **Board fix: R44 and R45 (button pull-ups) moved to the front side.** They sat under the front of
  the side switches, where the Alps land pattern allows no copper and the switch body sits flat.
- **Encoder footprint corrected** to the Bourns land pattern (2.5 mm pin pitch, 2.1 mm tab slots).
- **Lid fixing changed:** the two M2 screws go through the top end wall into heat-set inserts in
  the lid. Screws from the back would have hit the end-cap board and encoder. The shaft opening in
  the top wall is a U-slot that the lid closes, so the end-cap board drops in from the back.
- Both boards re-checked after the changes: DRC 0 copper errors, 0 unconnected, parity clean.
  Production files regenerated.

### Changes from v0.6 (schematic and PCB, 2026-12-12)
- **Schematic and both PCBs are done** and pass KiCad's checks: ERC, netlist round trip, DRC with
  0 copper errors and 0 unconnected nets, schematic parity. Files are in `hardware/`; the
  production files for JLCPCB are in `hardware/fab/` (see `hardware/fab/README.md`).
- **Main board:** 22 × 90.3 mm, 4 layers (signal / GND / power planes / signal), every trace
  placed by hand. JLC assembles 168 parts across both sides.
- **End-cap board:** 20 × 16 mm, 2 layers, carries only the encoder
  (**Bourns PEC12R-4220F-S0024**). It joins the main board by a **4-wire link** soldered to pads,
  not a header (§4). The encoder's RC filters moved to the main board.
- **MCU pins re-assigned during routing** so traces don't cross (PINMUX.md v0.2): OLED_DC ↔
  OLED_PWR_EN, CHG_INT# ↔ FG_ALRT#, OSC44_EN ↔ OSC48_EN; I2S_OE#, SD_CD#, ENC_SW# and DAC_INT#
  moved. Firmware must use PINMUX.md v0.2.

### Changes from v0.5 (case layout and battery, 2026-12-12)
- **Battery chosen: a 602060 LiPo** (6.0 × 20 × 60 mm, 800 mAh listed, ~700–800 mAh expected),
  bought locally on Shopee. Estimated playback drops to **~18–28 h** (about 21 h typical), so
  R9 is close but not reliably met (§2.7).
- **The case gets deeper: 18 → 20.5 mm**, so the 6 mm cell has room to swell (§4).
- **Side buttons move up** to 68, 77 and 86 mm from the bottom, above the battery (§2.6, §4).
- **Case details added:** an orange accent collar under the knob, a lid that hooks under the bottom end wall and screws at the top, and the end-cap board
  joined to the main board by a right-angle header (§4).

### Changes from v0.4 (datasheet checks, 2026-12-12)
- **The DAC's logic runs at 1.8 V and the MCU's at 3.3 V**, so two level translators are added:
  SN74AVC4T774 for the audio data lines and PCA9306 for I2C (§2.2).
- **DAC rails settled:** three 1.8 V low-noise LDOs plus a 3.3 V supply (VP), with the power-up order
  the datasheet asks for (§2.2).
- **The DAC draws more than estimated:** ~14–22 mA at 1.8 V, not 10–15 mA. A **2.2 V buck
  pre-regulator (TLV62569)** now feeds the DAC's LDOs, so the battery estimate is **~26–36 h**
  (it would be ~23–31 h without it), at the 1000 mAh assumed then (§2.7).
- **OLED: switched to a ready-made module** (same 2.08" SH1122 glass on a small PCB, with its own
  12 V boost and a 7-pin 2.54 mm header). The bare panel turned out to need 24 fine-pitch (0.7 mm)
  solder joints. The TPS61040 boost is gone, and a load switch powers the module. The stick grows
  to **~113–115 mm** long (§2.5, §4).
- **Jack changed:** the PJ-313D has only 3 contacts and no detect switch. It's replaced by a jack
  with a switch, so the player can pause when the IEMs are unplugged (§2.2).
- **Power button** goes to the charger only. The MCU learns about presses from the charger's
  interrupt, which changes the timings slightly (§2.6).
- **Recovery boot mode corrected:** the ROM's USB serial downloader is BOOT_MODE = 01. Mode 00
  only works while the fuses are blank (§2.1).
- Parts found for the 24.576 MHz oscillator and the USB ESD protection (BOM.md).

(v0.3 → v0.4: MCU changed to the RT1021, UHS-I dropped, QSPI NOR flash added, OLED panel chosen.)

---

## 1. Requirements

| # | Requirement | Status |
|---|---|---|
| R1 | Plays FLAC (up to 24/192), WAV, MP3 from microSD; gapless playback, ReplayGain | ✅ |
| R2 | 3.5 mm single-ended output tuned for IEMs (low noise floor, low output impedance) | ✅ |
| R3 | Wired only, no Bluetooth or Wi-Fi in v1 | ✅ |
| R4 | 256×64 grayscale OLED, long axis along the stick | ✅ |
| R5 | Rotary knob (push switches Volume/Scroll mode) + 3 buttons | ✅ |
| R6 | One USB-C port for charging, fast mass storage, USB DAC mode and firmware updates | ✅ |
| R7 | Assembled by JLCPCB (parts from LCSC where possible), KiCad design | ✅ |
| R8 | Budget ≈ RM300 per unit | ✅ (estimate RM255–312) |
| R9 | Battery: ≥ 25 h wired playback with the screen mostly off (target) | 🟡 (~18–28 h estimated with the 602060; ~21 h typical) |
| R10 | USB transfer ≥ 15 MB/s with a good card (target; limited by the 3.3 V SD bus) | 🟡 |

## 2. Architecture

```mermaid
flowchart LR
  USB[USB-C] -->|VBUS| CHG[Charger + power path<br/>BQ25180]
  USB -->|D+/D- 480 Mbps, ESD| MCU
  CHG --> BAT[(LiPo 1-cell 602060<br/>~700–800 mAh)]
  CHG --> SYS[SYS rail]
  SYS --> BB[3.3 V buck-boost<br/>TPS63802]
  SYS --> PRE[2.2 V buck<br/>TLV62569]
  PRE --> LDO[Low-noise LDOs<br/>DAC rails, 1.8 V]
  BB -->|VP 3.3 V| DAC
  BB --> LS[Load switch<br/>TPS22919]
  LS --> OLED
  BAT --- FG[Fuel gauge<br/>MAX17048]

  MCU[i.MX RT1021<br/>Cortex-M7, 132-500 MHz<br/>256 KB RAM<br/>USB HS + PHY]
  MCU -->|FlexSPI| NOR[16 MB QSPI NOR<br/>W25Q128JV]
  MCU -->|uSDHC2 4-bit, 3.3 V| SD[(microSD)]

  OSC[Audio oscillators<br/>22.5792 / 24.576 MHz] -->|MCLK| DAC[CS43131<br/>DAC + HP amp]
  MCU -->|osc enable| OSC
  DAC -->|BCLK/LRCK master| MCU
  MCU -->|SAI data| DAC
  MCU -->|I2C| DAC
  DAC --> JACK[3.5 mm jack]

  MCU -->|LPSPI + DMA| OLED[2.08in 256x64 OLED module<br/>SH1122, 12 V boost on board]
  ENC[Rotary encoder + push<br/>end-cap board] -->|quadrature decoder| MCU
  BTN[3 side buttons] --> MCU
  MCU -->|I2C| FG
  MCU -->|I2C| CHG
```

### 2.1 MCU: NXP i.MX RT1021 ✅
- **Part:** MIMXRT1021CAF4B, LQFP-100 (14 × 14 mm). Cortex-M7 up to 400 MHz (500 MHz for the
  "D" consumer grade), 256 KB RAM (FlexRAM, configurable as TCM or OCRAM), no internal flash.
  - **Why LQFP-100:** the LQFP-144 is 22 mm across its leads, which doesn't fit a ~22 mm-wide PCB.
  - 🔍 The LQFP-100 has thin stock: 28 at JLC/LCSC plus about 80 from other suppliers. That is
    enough for prototypes; check again before ordering.
- **Peripherals used** (full pin map in [PINMUX.md](PINMUX.md); everything fits with 14 pads spare):
  - USB OTG1 (high speed, on-chip PHY)
  - uSDHC2 (4-bit, 3.3 V)
  - FlexSPI port A (boot flash, no DQS, ≤ 60 MHz)
  - SAI1 TX in slave mode (to the DAC)
  - LPSPI1 (OLED)
  - LPI2C1 (DAC, charger, fuel gauge)
  - ENC1 quadrature decoder through XBAR (knob)
  - GPIO interrupts (buttons)
  - LPUART1 (debug console)
- **Boot:** from a 16 MB QSPI NOR (W25Q128JV) on FlexSPI. It also holds the fonts (including CJK)
  and UI assets.
- **Clocks:** a 24 MHz crystal (system clock and USB PHY) and a 32.768 kHz crystal (RTC).
- **Power:** the on-chip DCDC makes the core voltage from 3.3 V (DCDC_IN), so an external inductor
  is needed. VDD_HIGH_IN, NVCC_GPIO and VDD_SNVS_IN run at 3.3 V; VDD_USB comes from VBUS.
- **Debug:** SWD on a Tag-Connect TC2030 footprint.
- **Boot modes** (BOOT_MODE1:0 on GPIO_EMC_17:16, read while the fuse BT_FUSE_SEL is unblown):
  00 = boot from fuses, **01 = USB serial downloader**, 10 = internal boot (our normal mode: a 10 k
  pull-up on BOOT_MODE1). For recovery, a test pad on each pin forces mode 01: BOOT_MODE1 to GND,
  BOOT_MODE0 to 3.3 V. With blank fuses, mode 00 also falls back to the serial downloader. The
  firmware must never blow BT_FUSE_SEL, so that the pins keep working.

**Measured MCU power** (NXP AN12204, RT1020 EVK, 3.3 V; details in BOM.md §1.1):

| Mode | Current |
|---|---|
| 396 MHz, full load | 53 mA |
| **132 MHz, full load** | **20 mA** |
| Idle (WFI) | 10 mA |
| Suspend | 0.3 mA |

The playback firmware runs the core at about 132 MHz and idles between decode bursts, so the MCU
draws an estimated ~11–14 mA.

### 2.2 Audio path ✅
- **CS43131** DAC with built-in headphone amp, QFN-40. Its low noise floor and ground-centred
  output (no output capacitors) suit IEMs. It has hardware volume control, and the I2C control
  interface includes headphone-detect.
- The **DAC is the clock master**: two low-jitter oscillators (22.5792 MHz for the 44.1 kHz family
  of sample rates, 24.576 MHz for the 48 kHz family; only one runs at a time) are enabled by the
  MCU. The MCU's SAI runs as a slave, so audio timing never depends on the MCU's PLLs.
  ✅ Confirmed in the datasheet (DS1155F2): XTI/MCLK takes an external clock, and in master mode
  the bit clock can run up to the MCLK rate. The internal PLL is only needed for clocks like
  19.2 or 12/24 MHz, which we don't use. The oscillators run from the 1.8 V rail, because XTI is
  in the 1.8 V domain.
- Supported formats: PCM 16/24/32-bit, 44.1–192 kHz in v1. The CS43131 can do 384 kHz, which
  could come later.
- Separate low-noise LDO rails (TPS7A20) for the DAC's analog supply, star ground, and the analog
  section kept away from the buck-boost converter, the OLED module's boost and the MCU's DCDC inductor.
- **DAC supplies** (datasheet: VA, VCP, VD and VL are 1.66–1.94 V; VP is 3.0–5.25 V):

  | Rail | Source | Current in playback (44.1 kHz, 32 Ω) |
  |---|---|---|
  | VA (analog) | TPS7A2018 #1, on its own | 7.8 mA |
  | VCP (headphone amp charge pump) | TPS7A2018 #2 | 3.8 mA idle, 12.4 mA at 0.1 mW per channel |
  | VD, VL (digital core and I/O), plus the two oscillators and the translators' 1.8 V side | TPS7A2018 #3 | 2.0–2.8 mA plus the oscillator |
  | VP | 3.3 V rail through an RC filter | ~30 µA |

  The datasheet gives 26 mW for the DAC idle in playback and 40 mW at 0.1 mW per channel output.
  **Power-up order:** VP first, then the 1.8 V rails in any order, then release RESET. Power-down is
  the reverse, with VP last. The 1.8 V LDOs are switched by the MCU (DAC_PWR_EN), so this order is
  guaranteed, and the DAC can be fully off in USB mode.
- **Logic levels:** the DAC's audio and I2C pins are 1.8 V, but every RT1021 I/O bank on the
  LQFP-100 is 3.3 V (a high input needs 0.7 × 3.3 V = 2.3 V). So:
  - **Audio lines:** SN74AVC4T774 (4 lines, each with its own direction). Bit clock and frame clock
    go DAC → MCU, data goes MCU → DAC, and one line is spare. Its output-enable keeps the
    MCU side high-Z during reset, so the boot straps on EMC_25–27 read low.
    🟡 The translator adds delay. Timing is fine up to 192 kHz (12.3 MHz bit clock). It must be
    checked before enabling 384 kHz.
  - **I2C:** PCA9306 between the 3.3 V I2C bus (charger, fuel gauge) and the DAC.
  - **RESET and INT** are in the DAC's VP domain (3.3 V), so they connect to the MCU directly.
  - **Oscillator enables:** a resistor divider (10 k / 12 k) takes each MCU output down to 1.8 V
    and keeps the oscillator off during reset. ✅ The SX2M sheet gives VIH ≥ 0.7·Vdd (1.26 V); the
    divider gives 1.8 V. OE left open means enabled, so the 12 k to GND is what holds it off.
- **Headphone jack with a detect switch**, wired to the DAC's HP_DETECT pin. The DAC raises INT on
  plug and unplug, and the firmware pauses on unplug. The PJ-313D chosen earlier has only 3
  contacts, so it's replaced (candidates in BOM.md §2).

### 2.3 Storage ✅
- microSD in a side slot the user can reach, 4-bit uSDHC2, exFAT, up to 1 TB.
- **3.3 V high-speed mode only** (50 MHz, 25 MB/s on the bus). The LQFP-100 can't do 1.8 V SD
  signalling, so UHS-I is out.
- **Transfer speed:** about 15–20 MB/s in practice, so loading a 64 GB library takes roughly
  1 hour. For a first bulk load, it's faster to put the card in the computer's reader.
- The SD card shares the GPIO_SD_B1 bank with the boot flash. The one shared pin (DAT1 / FlexSPI
  DQS) is handled as described in PINMUX.md.
- **RAM budget:** about 100–150 KB of read-ahead buffer (~1–1.5 s of CD-quality FLAC). That is
  fine, because a refill takes only a few milliseconds at SD speeds, and the card sits idle the
  rest of the time.
- The music library index (tags and sort order) is stored as a cache file on the card.

### 2.4 USB ✅
One USB-C port (5 V only, 5.1 kΩ CC pull-downs, USBLC6-2 ESD protection, a 90 Ω differential
pair: 0.25 mm traces with a 0.15 mm gap, about 95 Ω on the JLC04161H-7628 stack-up). The device appears to the computer as one combined USB device:

| Function | Notes |
|---|---|
| **Mass storage** | Shown only in "USB mode", while playback is stopped and the MCU has released the card. Large DMA transfers with double buffering, multi-block SD writes. About 15–20 MB/s (limited by the SD bus). |
| **USB DAC (UAC2)** | Asynchronous mode with a feedback endpoint, so the DAC's oscillators stay the clock master. Up to 24/192. |
| **Firmware update** | DFU through our own bootloader (e.g. MCUboot) in the NOR flash. The ROM's USB serial downloader is the brick-proof recovery path. |

- **USB library:** the NXP SDK's USB device stack (it has examples for mass storage on SD and
  USB Audio 2.0), or TinyUSB (supports the RT10xx parts).

### 2.5 Display ✅
- **2.08" 256×64 SH1122 OLED module** (Taobao, "2.08寸OLED显示屏模块 … SH1122 7针SPI接口",
  white, 7-pin header option, ¥47 ≈ RM28). Seller's figures:
  - Module **75.50 × 19.35 mm**. Display area 53.18 × 14.78 mm, pixel pitch 0.20 mm (the same
    glass as BuyDisplay's ER-OLED2.08-2).
  - 3.3 V supply, 4-wire SPI, 16 grey levels, −40 to 80 °C.
  - **7 pins at 2.54 mm:** GND, VCC, SCL, SDA (data in), RES, DC, CS.
  - The 12 V panel supply is made on the module.
  - 🔍 Not given: module thickness (PCB, glass and the parts on the back), the hole positions, and
    the boost circuit. Ask the seller for a drawing and schematic, or measure the first one.
- **Power:** a **TPS22919 load switch** (from the 3.3 V rail, enabled by OLED_PWR_EN) cuts the
  whole module when the screen is off, so it draws nothing in standby. A ferrite bead and 10 µF at
  the module's supply keep its boost converter's noise off the 3.3 V rail.
  - Cutting power erases the screen's memory, so waking it means a re-init and full redraw:
    ~100–150 ms, barely noticeable when the screen turns on.
  - The SH1122 power-up order (logic first, then the 12 V panel supply) is handled on the module.
    The firmware holds RES low until the supply has settled, then runs the init sequence.
- **Connection:** the module's 7 header pins solder straight through the main board, with the
  module's own PCB spaced just above it. This makes a rigid stack with no connector or cable. 🟡
  Confirm the spacing during the case block-out; 7 short wires are the fallback.
- **SPI speed:** ≤ 4 MHz (SH1122 serial clock cycle ≥ 250 ns at VDD 2.4–3.5 V). A full 8 KB frame
  (4 bits per pixel) takes ~16 ms, which is enough for UI animation. Partial updates cost less.
- **Current:** the bare panel's datasheet gives the 12 V current as 13 / 21 / 40 mA with 30 / 50 /
  100 % of the pixels lit. Through the module's boost from 3.3 V, a typical dark-background UI
  (~10–15 % lit) should cost **~17–28 mA** from the battery, and 30 % lit at full brightness
  ~55–60 mA. 🟡 Measure on the first module. The firmware keeps the UI mostly dark, and full-white
  screens are never used.
- **Lifetime:** 15,000 h to half brightness at 150 cd/m² (panel datasheet). To limit burn-in and
  save battery: screen timeout, dimming, and a slow pixel shift of static elements.
- **Firmware head start:** the module plugs straight onto the RT1020 EVK's headers, so the display
  driver and UI can be written before our board exists.

### 2.6 Controls ✅/🟡
| Control | Placement | Function |
|---|---|---|
| Rotary encoder with push (EC11-type, vertical shaft) | On a small **end-cap daughterboard** at right angles to the main board; rotates around the stick's long axis | **Push: switches the knob between Volume mode and Scroll mode.** Rotate: depends on the mode (see below). |
| Power / lock | Left side, top button (86 mm from the bottom; Alps SKRT side-push), wired to the charger | Hold ~0.5 s when off: on. Press ≥ 0.3 s: screen off and lock. Hold 2 s: off. Hold 10 s: forced off by hardware. |
| Play / Select | Left side, middle (77 mm) | Now Playing: play/pause. Menus: open or select the highlighted item. |
| Back | Left side, bottom (68 mm) | Short press: back one level. Long press: jump to Now Playing. |

**Knob modes** (the current mode is shown by a small icon on screen):

| Screen | Volume mode | Scroll mode |
|---|---|---|
| Now Playing | Volume | Previous / next track. Hold Play while turning to seek. |
| Menus and library lists | Volume | Move the highlight |

- When you open a menu, the knob switches to Scroll mode by itself. When you return to Now Playing,
  it goes back to whichever mode you last used there. 🟡 Confirm this behaviour once there's a
  firmware prototype.
- There are no dedicated prev/next buttons: track skipping is Scroll mode on Now Playing.
- Any button or the knob wakes the screen. The power button's timings come from the charger
  (it reports presses at 0.3 s and 2 s). A quick tap shorter than 0.3 s is ignored, which also
  protects against pocket presses.
- The knob is decoded in hardware, so there are no missed steps and no CPU load.
- ✅ Encoder: Bourns PEC12R-4220F-S0024 (12 mm, 24 detents, push switch, 20 mm flatted shaft), LCSC C18164805.

### 2.7 Power 🟡
- **Charger:** BQ25180 (I2C, power path so it can play while charging, ship mode). "Off" uses the
  charger's ship mode, which draws almost no current, and the power button wakes it.
  ✅ Confirmed in the datasheet:
  - The power button goes from the charger's TS/MR pin to GND, with the 10 k resistor TI asks for
    when no battery thermistor is used.
  - Holding it ~0.5 s wakes the charger from ship mode. Plugging in USB also wakes it.
  - While running, the charger raises an interrupt after 0.3 s (WAKE1) and 2 s (WAKE2) of holding.
    The MCU reads these over I2C, so it needs no GPIO of its own for this button.
  - A 10 s hold makes the charger enter ship mode by itself (configurable 5–20 s, or a hardware
    power cycle instead). That's the forced off if the firmware hangs.
  - On battery the charger checks the button every 200 ms, which is why presses shorter than
    that may be missed.
- **Fuel gauge:** MAX17048.
- **3.3 V rail:** TPS63802 buck-boost, feeding the RT1021's DCDC_IN, VDD_HIGH_IN and I/O banks.
- **Low-noise rails:** three TPS7A2018 (1.8 V) for the DAC (see §2.2), switched by the MCU.
- ✅ **2.2 V buck pre-regulator** (TLV62569, SOT-23-5, from SYS) feeds the three DAC LDOs.
  Running them from 3.3 V would burn about 45 % of the DAC's power as heat; this saves ~4–6 mA
  (~4–5 h).
  - 2.2 V leaves the LDOs 0.4 V of headroom, enough to keep their ripple rejection high.
  - It's enabled by DAC_PWR_EN together with the LDOs, after the 3.3 V rail (VP) is up, which keeps
    the DAC's power-up order.
  - At light load it switches in bursts (PFM), and the burst frequency can fall in the audio band.
    The TPS7A20s reject ~95 dB at 1 kHz. A footprint for a ferrite bead plus capacitor between the
    buck and the LDOs is the fallback if noise shows up on the first board.
- **Battery:** ✅ single-cell LiPo pouch, **602060: 6.0 × 20 × 60 mm, 800 mAh listed**, from a
  local Shopee seller (about RM17). Its listed capacity works out to ~110 mAh/cm³, a little above
  the ~95–105 that thin cells usually reach, so plan on **~700–800 mAh**. It sits behind the main
  board in the lower ~65 mm of the stick (§4). Measure the real cell (thickness, length with its
  protection board, connector) before fixing the case depth.
  - A bigger option from the same seller is the **802060** (8 × 20 × 60 mm, 1000 mAh listed):
    ~24–36 h, but the case would grow to ~22.5 mm deep.
- **Runtime estimate**, wired, screen off:

  | Part | Current |
  |---|---|
  | MCU (measured basis) | ~12 mA |
  | DAC via the 2.2 V pre-regulator (datasheet; idle to 0.1 mW per channel) | ~10–16 mA |
  | One oscillator | ~3–6 mA |
  | Other (fuel gauge, regulators, translators, SD idle) | ~3–4 mA |
  | **Total** | **~28–38 mA: about 18–28 h on 700–800 mAh** |

  Battery currents assume a 3.7 V cell, ~90 % for the 3.3 V buck-boost and ~83 % for the 2.2 V buck
  at this light load. Typical IEM listening is at or below 0.1 mW, so real use should land in the
  upper half of the range, about 21 h. **R9 (≥ 25 h) is only met with a full 800 mAh and a light
  load.** The 802060 cell, or firmware savings (clock scaling, one oscillator off), would close the gap.

  **Screen on** adds ~17–28 mA for a typical UI (§2.5): with the screen always on,
  700–800 mAh lasts about 11–18 h. Screen timeout is still the biggest battery-life lever.

## 3. Firmware plan (overview)
- **Tools:** MCUXpresso SDK, with MCUXpresso IDE or VS Code plus the MCUXpresso extension.
  Pin and clock configuration in the MCUXpresso Config Tools. SWD debugging with a J-Link or
  MCU-Link.
- **Real-time OS:** FreeRTOS (included in the SDK). Tasks: decoder, SD reader, UI, USB, power
  management.
- **Libraries:**
  - SD and file system: the SDK's SD/MMC stack with FatFs and exFAT.
  - Decoders: dr_flac, dr_wav and minimp3. All are small, single-file and permissively licensed.
  - UI: a custom 4-bit framebuffer renderer with a bitmap font, including CJK glyphs (stored in
    the NOR flash).
- **Playback pipeline:**
  1. Read-ahead from SD into RAM.
  2. Decode.
  3. Gapless joining between tracks, then ReplayGain.
  4. Feed the SAI by DMA (ping-pong buffers).

  The firmware drops the core to about 132 MHz and idles between decode bursts.
- **Code placement:** time-critical code (decoders, ISRs) runs from ITCM RAM; everything else runs
  in place from the QSPI flash (XIP) with the cache on.
- **Development hardware, before the PCB exists:** a **MIMXRT1020-EVK** (it has a microSD slot,
  QSPI flash, USB and an onboard audio codec). Goal: get SD-to-SAI playback and USB mass storage
  working on it.

## 4. Mechanical 🟡

Envelope: **102.2 × 25 × 20.5 mm body, 115.2 mm with the knob**, a rectangular
bar with chamfered long edges. The length comes from the OLED module (75.5 mm) plus the jack and
USB-C below it and the encoder above it. The depth comes from the 6 mm battery. An interactive 3D
layout is in [case-model/index.html](case-model/index.html); the printable case is in
[hardware/case](hardware/case/README.md).

```
 top end:     [ knob on end-cap board, orange accent collar ]
 front face:  [ OLED module 256x64 (75.5 x 19.35 mm), long axis vertical ]
 left side:   power/lock (86 mm) · play/select (77 mm) · back (68 mm)
 right side:  microSD slot · USB-C
 bottom end:  3.5 mm jack
```

**Depth stack (front to back):** 1.2 mm wall, OLED module (~6 mm, unconfirmed), 1.2 mm gap,
1.6 mm main board, 2.2 mm for the back-side parts (the flash is the tallest), then 0.3 mm
clearance, the battery space (6.6 mm at 20.5 mm deep, for the 6.0 mm cell), 0.2 mm and the
1.2 mm back wall.

- **Main board:** 4 layers, about 22 × 90 mm, running the length of the stick. Front side: jack,
  USB-C, the fuel gauge and low passives (≤ 1 mm) under the module. Back side: MCU, DAC, flash, power parts, microSD socket
  and the three side buttons.
- **Side buttons on the board back:** the module leaves only 1.6 mm beside it, too little for the
  switches. They sit above the battery, at a 9 mm pitch; printed caps stick out 0.5 mm from the
  left wall.
- **Battery:** behind the board, in the lower ~65 mm of the stick, with its protection board at the
  top end. Its 20 mm width only fits below the buttons, which is why they sit high.
- **End-cap board** (20 × 16 × 1.6 mm, 2 layers) for the encoder, joined to the main board by a
  **4-wire link** (ENC_A, ENC_B, ENC_SW, GND; 28 AWG, ~15 mm). The wires go from the main board's
  4 holes (J5, 2.54 mm pitch, above the OLED header) to 4 SMD pads (J7) on the back of the
  end-cap board, under the encoder. The encoder's pins and mounting tabs leave no room on the
  end-cap board for through-holes.
  - Printed ribs behind the end-cap board take the knob's push force, and the board is held by
    a cradle in the case, so the wires carry only signals.
  - The encoder's 7 mm boss passes through a U-slot in the top wall without a nut; the lid closes
    the slot under it.
  - 10 k pull-up + 10 k / 10 nF RC filters on each encoder line sit on the main board, next to J5.
- **Case:** ✅ designed (`hardware/case`), MJF PA12 or resin from JLC3DP. The front shell carries
  both end walls; the back is a lid whose tongue hooks into the bottom end wall. Two M2 × 5
  countersunk screws go through the top end wall into heat-set inserts in the lid. The battery
  fills the bottom corners. Before printing, measure the display module's real thickness
  (6.0 mm is assumed) and the jack's height; see the case README.
- **Signature detail: accent collar.** A thin signal-orange ring between the case and the knob,
  plus an orange index line on the knob: the only colour on a graphite body.
- With no radio, the case material is unconstrained. The knob is printed or turned aluminium.

## 5. Cost
About **RM263–320 per unit** at a 10-unit batch; see BOM.md §8. The first prototype batch will
cost more per unit because of setup fees and extended-part fees. Expect at least one board
revision.

## 6. Open questions and checks
1. ✅ Battery: 602060 (§2.7). Measure the real cell before fixing the case depth.
2. ✅ Encoder: PEC12R-4220F-S0024. ❓ Knob diameter.
3. ❓ Is a hold/lock slide switch needed, or is the power button's lock enough?
4. ❓ Case finish and colour.
5. 🔍 Datasheet and stock checks:
   - ✅ RT1021 LQFP-100 pin mux: everything fits (see PINMUX.md).
   - ✅ USB recovery: BOOT_MODE = 01 is the serial downloader. Mode 00 only drops into it while the
     fuses are blank (§2.1).
   - ✅ CS43131 supply rails, currents, power-up order and master-mode clocking (§2.2).
   - ✅ 24.576 MHz oscillator: SX2M24.576M20F30TNN, the same family as the 22.5792 MHz one.
   - ✅ BQ25180 wake from ship mode on a button press, and press reporting (§2.7).
   - ✅ USB ESD: the genuine ST USBLC6-2SC6 is C7519, but LCSC has only 40. Second-source parts with
     the same pinout are in stock (BOM.md §4).
   - ✅ Jack: the PJ-313D has no detect switch, so it's replaced.
   - Boot ROM's use of the DQS pad, which is shared with SD DAT1. Test on the EVK; a 0 Ω isolation
     option goes on the PCB.
   - The LQFP-100's stock before ordering.
   - ✅ OLED: switched to the 7-pin module (§2.5).
   - OLED module: get the drawing and schematic (or measure one): thickness, header position, hole
     positions, boost current.
   - Audio translator timing before enabling 384 kHz.
   - ✅ Oscillator enable threshold: VIH 0.7·Vdd, and OE open means enabled. The divider is right.
   - ✅ Replacement jack: PJ-342 (C668606).
6. ✅ 2.2 V pre-regulator for the DAC LDOs: added (§2.7).

## 7. Deferred to v2: Bluetooth
- The aptX family is possible with a **Feasycom FSC-BT1035** (Qualcomm QCC3056) transmitter module:
  I2S input, controlled by AT commands, supports SBC/aptX/aptX HD/aptX LL/aptX Adaptive.
  It would use a second SAI and a UART on the RT1021.
- LDAC: no off-the-shelf transmitter module was found.

## 8. Next steps
1. Order a MIMXRT1020-EVK and start firmware bring-up (SD → SAI playback, USB mass storage).
2. Close the remaining checks in §6: EVK tests, the replacement jack, the OLED module's
   dimensions. Order 2–3 modules now, for the EVK and for measuring.
3. Order the 602060 (and an 802060 to compare) and measure both. Measure the OLED module, then
   print a first case from `hardware/case` (✅ designed; drawings for the encoder, jack, microSD
   socket, USB-C and switches are now used).
4. ✅ Schematic in KiCad (`hardware/main`, `hardware/endcap`).
5. ✅ PCB layout, both boards; DRC clean. Pre-order checklist in `hardware/fab/README.md`:
   items 3, 6, 7 and 8 are resolved. Still to do: check part rotations in JLC's preview and
   stock. Then order 5 prototypes.
