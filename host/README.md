# Host tools

Python scripts that run on the lab PC. Install once:

```
pip install pyserial numpy matplotlib
```

## capture.py

Runs one capture and saves the raw dump to `data/raw/`, with the run conditions as `#` lines at the top (date, commands, `STAT?` reply, firmware commit, notes). Commit these files. Results without their conditions earn no marks.

```
python host/capture.py --port COM5 --label t1_hw_L0_b1 --setup "TRIG 1000" "LOAD IDLE" --run "CAPTURE 4096" --note "AD2 strobe 50 us after trigger"
```

- `--port`: the ST-Link COM port (Device Manager on Windows, `ls /dev/tty.usbmodem*` on a Mac)
- `--label`: short run name. Suggested pattern: `t<test>_<trigger or path>_L<load>_b<block>`
- `--setup`: commands sent first, each must reply OK
- `--run`: `CAPTURE <n>`, `LATENCY <n>`, `ACCEL <n>` or `LINK <n>`
- `--commit`: the firmware commit flashed on the board, if it is not your local HEAD

Close Tera Term first, since only one program can hold the COM port.

## run_tests.py

Runs a whole test: every cell and block, with the right setup commands and labels, then runs `analyze.py` on the result. It stops and tells you when to change wiring, and asks for AD2 readings where a test needs them (they are saved to `data/raw/` too).

```
python host/run_tests.py --port COM5 t2
python host/run_tests.py --port COM5 t2 --only dma_L4     (redo one cell)
```

| Job | What it runs |
| --- | --- |
| `w1` | TRIG at 10 Hz, 1 kHz, 10 kHz with the PSC/ARR setting error, your AD2 readings, and one strobe capture |
| `w2` | 4096-event count check against the AD2 edge counts |
| `t0` | Clock check from the AD2 frequency reading |
| `t1` | Trigger jitter, HW and SW under L0 to L3, 3 blocks each |
| `t2` | Pairing latency, DMA and ISR under L0 to L4, 3 blocks each |
| `t3` | Strobe delay under L0 and L3 |
| `t4` | Rate limit: doubles the rate from 10 kHz until a block loses an event, per path, under L0 and L3 |
| `t5` | Cross-check with P1 at 100 Hz on the DMA path, then `POS?` |
| `t6` | 4096 accelerometer samples |
| `t7` | 1000 `POS?` requests at 20 Hz during a P1 move |

## analyze.py

Reads one or more dumps (several files = several blocks of one test cell) and prints n, mean, standard deviation, min, median, 99th, 99.9th, max and peak-to-peak, all in ns.

| Test | Command |
| --- | --- |
| 0, clock check | `python analysis/analyze.py clock --measured <Hz on PA8> --nominal 1000` |
| 1, trigger jitter | `python analysis/analyze.py periods data/raw/*t1_hw_L0_b*.txt --hz 1000 --hist t1_hw_L0.png` |
| 2, pairing latency | `python analysis/analyze.py latency data/raw/*t2_dma_L0_b*.txt` (prints PASS or FAIL against 10 µs) |
| 3, strobe delay | `python analysis/analyze.py strobe data/raw/*t3_L0_b*.txt` |
| 4, rate limit | `python analysis/analyze.py count data/raw/*t4_dma_L0*.txt` (records and overcaptures per block) |
| 5, cross-check | `python analysis/analyze.py velocity data/raw/*t5*.txt --counts-per-mm 100` |
| 6, accelerometer clock | `python analysis/analyze.py accel data/raw/*t6*.txt --clock-ppm <Test 0 result>` |
| 7, link response | `python analysis/analyze.py link data/raw/*t7*.txt` |
| Report tables | `python analysis/analyze.py summary t2` (also `t1`, `t3`): one Markdown row per cell |

Every time difference is unsigned 32-bit subtraction, `(b - a) mod 2^32`, so the TIM2 wrap every 53.7 s does not break anything.
