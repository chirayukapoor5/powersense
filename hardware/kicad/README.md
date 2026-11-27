# KiCad prototype

Open `powersense.kicad_pro` in KiCad 10. The project uses its bundled project-local symbol and footprint libraries. `hardware/design.json` records pin connections, value candidates and initial placement. The routed .kicad_pcb is the authoritative geometry.

The two-layer board uses top placement and a bottom ground fill. Primary power traces were defined manually. Freerouting 2.6.0 completed connectivity, then the routing was checked and corrected for VIN clearance, connector ground, silk and independent shunt taps. The routing engine placed some bottom tracks, so inspection of hot-loop and ground-return geometry remains necessary.

Reproduce the checks:

```sh
kicad-cli sch erc --exit-code-violations powersense.kicad_sch
kicad-cli pcb drc --schematic-parity --exit-code-violations powersense.kicad_pcb
```

The initial placement can be regenerated with KiCad's Python interpreter using `hardware/generate.py --board --dsn`. Generate into a separate working copy, since this command recreates the initial board. From that state import a Specctra session with `hardware/finalize_layout.py build/powersense.ses`. The routed release file is stored directly to avoid variation caused by autorouter settings and optimization. The 3D image represents the bare board geometry, with component models absent from the custom footprints.
