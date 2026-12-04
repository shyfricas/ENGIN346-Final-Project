# ENGIN346-Final-Project

Team 2 (P2): radar trigger and aperture-position timestamping unit. 

Team members:
- Ahmed Ahmed
- Shaliah Fricas
- Sidi Chakkour
- Murad Eyvazov

Open `project.uvprojx` in Keil uVision 5. All tunable constants are in `config.h`.

## Week 1

- TIM1 CH1 hardware trigger on PA8 (D7), 10 Hz to 10 kHz
- TIM2 timestamps at 80 MHz: trigger on PA0 (A0), strobe on PB10 (D6)
- Commands over the ST-Link COM port at 460800 baud

Wiring: jumper PA8 to PA0. Analog Discovery 2 strobe output (0 to 3.3 V) to PB10. All grounds tied.

| Command | What it does |
| --- | --- |
| `TRIG <hz>` | Starts the trigger on PA8 at 10 to 10000 Hz, e.g. `TRIG 1000` |
| `TRIGSW <hz>` | Starts the software trigger on PA9 (D8) instead, e.g. `TRIGSW 1000`. Move the PA0 jumper to PA9 |
| `TRIGOFF` | Stops either trigger |
| `LOAD <type>` | Sets the load for the next captures: `LOAD IDLE`, `LOAD UART`, `LOAD STORM 5` or `LOAD STORM 20` |
| `CAPTURE <n>` | Records the next n triggers and the strobes between them, then prints their times |
| `STAT?` | Shows the trigger, the PSC and ARR in use, the load, and whether a capture is running |

Every command replies `OK` or `ERR <code> <reason>`.

Times in the dump are raw TIM2 ticks of 12.5 ns. Subtract them as unsigned 32-bit so the wrap at 53.7 s is harmless.

## Week 3

- TIM3 counts the rig's encoder (A on PA6/D12, B on PA7/D11, teed from P1)
- Two latching paths: DMA (TIM2 CH1 and CH2 both capture PA0, DMA copies the edge time and TIM3->CNT, no interrupt) or ISR
- SSD1306 OLED on I2C1 (PB8 SCL, PB9 SDA)
- ICM-42688-P accelerometer on SPI2 (PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS), data-ready on PB11 (TIM2 CH4). 3.3 V only
- Link to P1's board on USART3 (PC4 TX, PC5 RX), 115200 baud

| Command | What it does |
| --- | --- |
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

## Running the tests

`tools/run_tests.py` runs every cell of a test and analyzes it. Who runs what is in `docs/test_plan.md`.

## Repository layout

- `docs/P1_P2_interface.md`: link and wiring spec agreed with the P1 team
- `docs/test_plan.md`: every test, its wiring, and who runs it
- `tools/`: host scripts for running captures and analyzing dumps (see `tools/README.md`)
- `data/raw/`: raw dumps from every test run, committed with their run conditions
