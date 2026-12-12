#!/bin/sh
# regenerate schematics, run ERC, export netlists, run the connection audit
set -e
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
cd "$(dirname "$0")"
PYTHONIOENCODING=utf-8 python -I gen_sch.py
for b in main/solace_main endcap/solace_endcap; do
  "$K" sch erc --severity-all --exit-code-violations --output ../$b.erc.rpt ../$b.kicad_sch
  "$K" sch export netlist --format kicadsexpr --output ../$b.net ../$b.kicad_sch >/dev/null
done
PYTHONIOENCODING=utf-8 python -I verify.py
"/c/Program Files/KiCad/10.0/bin/python.exe" fpcheck.py | tail -1
