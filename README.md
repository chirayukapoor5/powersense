# PowerSense

**Intelligent Power Management and Mixed-Signal Diagnostic Platform**

PowerSense is a simulation-first engineering demonstrator for a 12 V nominal to 5 V, 2 A industrial sensor node. It lets reviewers inspect why a rail can reset, whether voltage and current measurements are credible, and what to check at the bench. This independent portfolio project evaluates commercial Texas Instruments components and is unaffiliated with Texas Instruments.

[Engineering dashboard](https://chirayukapoor5.github.io/powersense/) · [Completion report](verification/reports/completion.md) · [Requirements and results](verification/reports/verification.md) · [Technical application note](docs/application-note/powersense-application-note.pdf) · [Source datasheets](docs/datasheet-register.csv)

![Engineering verification](https://github.com/chirayukapoor5/powersense/actions/workflows/verification.yml/badge.svg)

## Design and evidence

```mermaid
flowchart LR
  A["9–16 V protected input"] --> B["LMR33630 400 kHz buck"] --> C["5 V load terminal"]
  A --> L["TPS7A1601 independent 3.3 V"]
  A --> M["Voltage / current sensing"]
  C --> M
  L --> M
  M --> D["TLV9062 + INA190A2 + ADS1115 + TMP117"]
  D --> E["C++ host diagnostics"]
  B --> F["ngspice waveforms"]
  E --> G["Vite / React engineering dashboard"]
  F --> G
```

| Result | Disposition |
| --- | --- |
| 4.974–5.016 V at the load terminal across 12 DC corners | Behavioural ngspice |
| 10.83 mVpp at 12 V / 2 A | Behavioural ngspice, raw switching samples |
| 90.74% estimated efficiency | Analytical protected-plane estimate |
| 2.087% current error budget at 100 mA | Analytical failure of the ±2% requirement |
| 20 ms persistent electrical replay latency | Software-in-the-loop from first observable frame |
| 18 deterministic replays | Software-in-the-loop, synthetic inputs and two simulation-derived cases |
| Physical performance | NOT EXECUTED |

The reference hardware uses a synchronous LMR33630ADDA, two INA190A2 shunt amplifiers, TLV9062 divider buffers, ADS1115 muxed acquisition, TMP117 local temperature, and a TPS7A1601 3.3 V supply. The schematic reserves an MSPM0G3507 interface. The C++ drivers and diagnostics run under a desktop host.

![ngspice startup and switching ripple](verification/evidence/switching.png)

[Editable KiCad project](hardware/kicad/powersense.kicad_pro) · [Annotated schematic PDF](hardware/kicad/powersense-schematic.pdf) · [BOM](hardware/bom.csv)

![Unmanufactured PCB rendered by KiCad](hardware/kicad/pcb-top.png)

The editable board and prototype outputs require engineering review before fabrication. The behavioural controller, temperature fixtures, and synthetic fault inputs carry explicit provenance. The low-speed ADC shows filtered telemetry. The independent SPICE waveform provides the switching-ripple evidence.

![Dashboard overview captured from the production build](docs/screenshots/overview.png)

[Oscilloscope screenshot](docs/screenshots/oscilloscope.png) · [KiCad isometric view](hardware/kicad/pcb-isometric.png)

## Reproduce

Install Python 3.12, Node 22 or later, CMake with a C++17 compiler, ngspice and optionally KiCad 10. KiCad 10 is needed for local ERC and DRC. The software suite can run with the optional EDA check recorded as blocked.

Linux with tools on PATH:

```sh
make setup
make verify
```

Windows PowerShell with the venv and executables installed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix web
Push-Location web
npx.cmd playwright install chromium
Pop-Location
.\.venv\Scripts\python.exe scripts\verify.py --ngspice 'C:\tools\Spice64\bin\ngspice_con.exe' --kicad 'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
```

Use `--cmake-generator "MinGW Makefiles"` with MinGW on PATH, or use CMake's default Visual Studio generator when configured. Set `BROWSER_EXECUTABLE` to a locally installed Chromium executable if preferred. Paths above are examples. The separate phases are `calculate`, `simulate`, `firmware-test`, `report` and `web-build`. `npm run dev --prefix web` serves the dashboard. The pipeline saves sampled waveform CSVs, simulator inputs and logs in `build/simulation`, generated reports in `verification`, and the static build in `web/dist`.

The independent [vendor-model fixture](simulation/pspice/) expects the licensed model to be obtained separately. The [calculation workbook](analysis/notebooks/design.ipynb) uses the repository equations and can be opened with Jupyter.

## Documentation

- [Architecture and timing](docs/architecture/system.md) · [Component trade-offs](docs/component-selection.md) · [Design review](docs/design-review.md)
- [Quick start](docs/quick-start.md) · [Five fictional customer investigations](docs/customer-cases.md) · [Fault rules](docs/diagnostic-rules.md)
- [Lab guide](docs/laboratory-guide.md) · [FMEA](docs/risk-register.csv) · [Technical limitations and audit](verification/reports/audit.md)
- [Interview preparation](docs/interview.md) · [Portfolio materials](docs/portfolio.md) · [Interview slides](docs/presentation/powersense-interview.pptx) · [Executive summary](docs/application-note/powersense-executive-summary.pdf)

## Static hosting

Run `npm run build --prefix web` after generating the evidence and supporting PDFs. Serve or upload the contents of `web/dist` as a static site. In GitHub Pages settings select **GitHub Actions** as the source. The included workflow verifies the software, uploads the evidence bundle and deploys the static build on a successful main-branch run.
