# ENGIN346-Final-Project

**Demo video:** [ENGIN346_P2_Demo](https://drive.google.com/file/d/1_3jub3nYDOyIz4h9x-b1F8-CCTiDHaxO/view?usp=sharing). About 6 minutes. The AD2 stands in for P1's encoder; P1's submission shows the motion stage.**Demo video:** _(link to be added)_

## AI assistance

The repository layout for the grading rubric was organized with help from Claude (Anthropic). That covers moving files into
firmware/, host/ and analysis/, generating data/runs.csv, the figure script analysis/make_figures.py.
It also built the draft for all the contributions leaving the final input for us to write in.

Team 2 (P2): radar trigger and aperture-position timestamping unit on a NUCLEO-L476RG, register-level CMSIS, no HAL.
Ahmed Ahmed, Shaliah Fricas, Sidi Chakkour, Murad Eyvazov. Final report: [`docs/report.pdf`](docs/report.pdf).

## Build and flash

1. Install Keil uVision 5 (MDK-ARM, compiler V6) with the STM32L4xx device pack.
2. Open `firmware/project.uvprojx`.
3. Build (F7). The expected result is in `firmware/build_log.txt`: 0 errors, 0 warnings.
4. Connect the Nucleo over USB and Download (F8), then press the black reset button.

Every constant another bench might change (clocks, baud rates, rate limits, filter, I2C and SPI timing, NVIC priorities) is in `firmware/inc/config.h`, and nothing else is.

## Wiring

Full table: [`docs/pin_map.md`](docs/pin_map.md). Tie every ground first, then:

- Jumper PA8 (D7) to PA0 (A0). For the software trigger, move it to PA9 (D8).
- AD2 trigger input from PA8; AD2 pattern generator (0 to 3.3 V, check on the scope first) into PB10 (D6), one pulse 50 us after each rising edge.
- Encoder A and B teed from the P1 rig into PA6 (D12) and PA7 (D11).
- OLED on PB8 (SCL) and PB9 (SDA). Accelerometer on SPI2 (PB13, PB14, PB15, CS PB12), INT1 into PB11.
- P1 link: PC4 to P1's PC5, PC5 to P1's PC4. PA8 also to P1's PB6.

## Commands

Over the ST-Link COM port at 460800 baud. Every command replies `OK` or `ERR <code> <reason>`. The interface agreed with P1 is in [`docs/interface_spec.md`](docs/interface_spec.md).

| Command | What it does |
| --- | --- |
| `TRIG <hz>` | Starts the trigger on PA8 at 10 to 10000 Hz, e.g. `TRIG 1000` |
| `TRIGSW <hz>` | Starts the software trigger on PA9 (D8) instead, e.g. `TRIGSW 1000`. Move the PA0 jumper to PA9 |
| `TRIGOFF` | Stops either trigger |
| `LOAD <type>` | Sets the load for the next captures: `LOAD IDLE`, `LOAD UART`, `LOAD STORM 5` or `LOAD STORM 20` |
| `CAPTURE <n>` | Records the next n triggers and the strobes between them, then prints their times |
| `STAT?` | Shows the trigger, the PSC and ARR in use, the load, and whether a capture is running |
| `ZERO` | Sets the encoder count to 0. Send it with the carriage at home |
| `PATH DMA` / `PATH ISR` | Latching path for the next captures |
| `LOAD OLED` | Load L4: the OLED keeps redrawing during the capture |
| `LATENCY <n>` | Same as `CAPTURE`, but records the pairing latency instead of the encoder count |
| `ACCEL <n>` | Records n accelerometer data-ready times and samples, then dumps `I,<k>,<t>,<a>` lines (a in counts, 16384 per g) |
| `WHOAMI?` | Accelerometer WHO_AM_I, should be `0x47` |
| `POS?` | Asks P1 for its position. Reply: `OK POS,<p1 t_us>,<p1 enc>,<p1 state>,<p2 enc>,<p1 - p2>,<response us>` |
| `LINK <n>` | Sends `POS?` n times at 20 Hz and dumps `P,<k>,<t_req>,<t_first>,<t_end>,<p1 enc>,<p2 enc>` lines |

`TRIG` accepts up to 5.12 MHz so Test 4 can go past 10 kHz. `TRIGSW` stays at 10 kHz max.

`STAT?` now ends with the path and the encoder count: `OK STAT,<trig>,<hz>,<psc>,<arr>,<path>,<load>,<state>,<overcaptures>,<enc>`.

## Host scripts

```
pip install -r host/requirements.txt
python host/run_tests.py --port COM5 t2              (runs every cell of a test, then analyzes it)
python host/run_tests.py --port COM5 t2 --only dma_L4
python analysis/analyze.py summary t2               (report table from data/raw)
python analysis/make_figures.py                     (every report figure, into analysis/figures/)
python analysis/make_runs_csv.py                    (rebuilds data/runs.csv from the dump headers)
```

Jobs: `w1 w2 t0 t1 t2 t3 t4 t5 t6 t7`. Every dump is saved to `data/raw/` with its date, the commands sent, the `STAT?` reply and the firmware commit at the top. More in [`host/README.md`](host/README.md); who runs what in [`docs/test_plan.md`](docs/test_plan.md).

## Repository layout

```
README.md            build, wiring, commands, host scripts
firmware/            Keil project: src/, inc/
  inc/config.h       every tunable constant
  build_log.txt      Keil output for this commit
host/                capture.py, run_tests.py, requirements.txt
data/raw/            every dump used in the report, never edited
data/runs.csv        one row per run: file, date, trigger, rate, path, load, events, generator, commit
analysis/            analyze.py, make_figures.py, make_runs_csv.py
docs/
  interface_spec.md  P1/P2 command, dump and POS? formats
  pin_map.md         final pin map
  predictions.md     Test 1 and L4 predictions, with when each was written
  test_plan.md       every test, its wiring and who runs it
  report.pdf         final report
  contributions/     one file per student
  evidence/          terminal screenshots for Test 7
```
