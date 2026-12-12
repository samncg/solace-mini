<p align="center">
  <img src="docs/icon.png" width="160" alt="Solace Mini icon: a drawing of a cat-eared listener with in-ear monitors">
</p>

<h1 align="center">Solace Mini</h1>

<p align="center">
  A pocket stick player for lossless music: microSD in, 3.5 mm out, one knob, no Bluetooth.
</p>

<p align="center">
  <img alt="Status: hardware designed, not yet built" src="https://img.shields.io/badge/status-hardware%20designed%2C%20not%20yet%20built-orange">
  <img alt="KiCad 10" src="https://img.shields.io/badge/KiCad-10-314CB0">
  <img alt="MCU: i.MX RT1021" src="https://img.shields.io/badge/MCU-i.MX%20RT1021-1f6feb">
  <img alt="DAC: CS43131" src="https://img.shields.io/badge/DAC-CS43131-555">
  <img alt="License: CERN-OHL-S-2.0 and MIT" src="https://img.shields.io/badge/license-CERN--OHL--S--2.0%20%2B%20MIT-2ea44f">
</p>

<p align="center">
  <img src="hardware/case/renders/case_front.png" width="260" alt="Render of the assembled player">
  &nbsp;&nbsp;
  <img src="hardware/case/renders/case_exploded.png" width="260" alt="Exploded render of the case and boards">
</p>

---

## What it is

Solace Mini is a small digital audio player shaped like a stick, about **115 × 25 × 20.5 mm**,
made for in-ear monitors. It plays FLAC, WAV and MP3 from a microSD card through a Cirrus Logic
headphone DAC, shows what's playing on a 256 × 64 grayscale OLED, and is driven by a push-knob on
the top end plus three side buttons. One USB-C port charges it, copies music, and later turns it
into a USB DAC.

Everything in this repository is generated from scripts: the schematic, the hand-placed 4-layer
board, the production files, the assembly panel, the 3D-printed case, and even the silkscreen
artwork.

| | |
|---|---|
| **MCU** | NXP i.MX RT1021 (Cortex-M7, up to 500 MHz, 256 KB RAM, USB 2.0 HS with PHY) |
| **Storage** | microSD (4-bit SDIO), 16 MB QSPI NOR for firmware and fonts |
| **Audio** | Cirrus Logic CS43131 DAC + headphone amp, 1.8 V low-noise rails, dedicated 44.1k / 48k-family oscillators |
| **Output** | 3.5 mm single-ended with plug detect |
| **Display** | 2.08" 256 × 64 SH1122 OLED module, 16 gray levels |
| **Controls** | Bourns PEC12R push encoder, 3 side buttons |
| **Power** | 1-cell LiPo (602060, ~700–800 mAh), BQ25180 charger, MAX17048 fuel gauge, TPS63802 buck-boost |
| **Battery life** | ~18–28 h of playback with the screen off (estimate) |
| **Board** | 22 × 90.3 mm, 4 layers, white mask with black silkscreen, assembled on both sides |
| **Case** | 7 printed parts: shell, lid, knob, accent collar, 3 button caps |
| **Target cost** | about RM300 per unit |

## The board

<p align="center">
  <img src="hardware/art/preview_front.png" width="820" alt="Render of the front of the main board, with the portrait in black silkscreen">
</p>

The front of the main board carries the portrait from the icon above, traced into smooth
silkscreen outlines by [`hardware/gen/art.py`](hardware/gen/art.py). It sits under the display
module, so it's a secret for whoever opens the case.

## Status

- [x] Specification and part selection ([SPEC.md](SPEC.md), [BOM.md](BOM.md), [PINMUX.md](PINMUX.md))
- [x] Schematic, ERC clean, every IC pinout checked against its datasheet
- [x] 4-layer main board and end-cap board, DRC clean, 0 unconnected nets
- [x] Production files for JLCPCB, including a 3-up assembly panel
- [x] Printed case designed from the board's part positions
- [ ] First prototype boards ordered and assembled
- [ ] Firmware (bring-up starts on the NXP RT1020 evaluation kit)

This is a first revision that hasn't been built yet. Expect bugs.

## Repository layout

```
SPEC.md               full specification, design decisions and changelog
BOM.md                parts, LCSC numbers, cost and runtime estimates
PINMUX.md             MCU pin assignment for the firmware
case-model/           interactive 3D model of the case (open index.html)
hardware/
  gen/                Python generators: schematic, board, routing, checks, panel, fab files
  main/               main board (KiCad 10 project, generated)
  endcap/             encoder board (KiCad 10 project, generated)
  panel/              3-up assembly panel (generated)
  lib/                custom symbols, footprints and 3D models
  fab/                JLCPCB Gerbers, BOM and placement files, plus ordering notes
  case/               CadQuery case generator, STEP/STL outputs and renders
  art/                the portrait and board previews
docs/                 icon
LICENSE               CERN-OHL-S-2.0 (hardware)
LICENSE-MIT           MIT (scripts)
```

## Building

The design lives in [`hardware/gen/design.py`](hardware/gen/design.py); the KiCad files are outputs.
You need KiCad 10 (its bundled Python runs the board scripts) and Python 3 with `numpy` and `Pillow`.

```bash
cd hardware/gen
bash build_sch.sh                                            # schematic, ERC, netlist round trip, rule checks
"/c/Program Files/KiCad/10.0/bin/python.exe" gen_pcb.py      # main board
"/c/Program Files/KiCad/10.0/bin/python.exe" gen_endcap.py   # end-cap board
python drc.py                                                # DRC summary
"/c/Program Files/KiCad/10.0/bin/python.exe" stitch.py       # ground stitching vias
"/c/Program Files/KiCad/10.0/bin/python.exe" panel.py        # 3-up panel and its DRC
python fab.py                                                # Gerbers, BOM and CPL in hardware/fab
```

The case is rebuilt with `python hardware/case/gen_case.py` (needs CadQuery). See
[`hardware/case/README.md`](hardware/case/README.md).

## Ordering

[`hardware/fab/README.md`](hardware/fab/README.md) has the order settings for JLCPCB: 4 layers,
JLC04161H-7628 stack-up, ENIG, white mask, epoxy-filled vias (there are vias in pads), 0.2 mm via
drill, and standard PCBA on both sides using the 3-up panel.

## Credits

Design and artwork by [ncgg.dev](https://ncgg.dev). Part datasheets belong to their manufacturers
and aren't included here.

## License

Solace Mini is open hardware.

- **Hardware** (everything under `hardware/` except the scripts, plus `docs/`): schematics, board
  layouts, footprints, 3D models, production files, case models and artwork are licensed under the
  [CERN Open Hardware Licence Version 2 – Strongly Reciprocal](LICENSE) (CERN-OHL-S-2.0). If you
  make and share a modified version, you must share its source too.
- **Software** (the `*.py` and `*.sh` scripts and `case-model/`): [MIT](LICENSE-MIT).

Source location: <https://github.com/samncg/solace-mini>

Copyright © 2026 samncg.
