# Host tools

Python scripts that run on the lab PC. Install once:

```
pip install pyserial numpy matplotlib
```

## capture.py

Runs one capture and saves the raw dump to `data/raw/`, with the run conditions as `#` lines at the top (date, commands, `STAT?` reply, firmware commit, notes). Commit these files. Results without their conditions earn no marks.

```
python tools/capture.py --port COM5 --label t1_hw_L0_b1 --setup "TRIG 1000" "LOAD IDLE" --run "CAPTURE 4096" --note "AD2 strobe 50 us after trigger"
```

- `--port`: the ST-Link COM port (Device Manager on Windows, `/dev/ttyACM0` on Linux)
- `--label`: short run name. Suggested pattern: `t<test>_<trigger or path>_L<load>_b<block>`
- `--setup`: commands sent first, each must reply OK
- `--run`: `CAPTURE <n>` or `LATENCY <n>`
- `--commit`: the firmware commit flashed on the board, if it is not your local HEAD

Close Tera Term first, since only one program can hold the COM port.

## analyze.py

Reads one or more dumps (several files = several blocks of one test cell) and prints n, mean, standard deviation, min, median, 99th, 99.9th, max and peak-to-peak, all in ns.

| Test | Command |
| --- | --- |
| 0, clock check | `python tools/analyze.py clock --measured <Hz on PA8> --nominal 1000` |
| 1, trigger jitter | `python tools/analyze.py periods data/raw/*t1_hw_L0_b*.txt --hz 1000 --hist t1_hw_L0.png` |
| 2, pairing latency | `python tools/analyze.py latency data/raw/*t2_dma_L0_b*.txt` (prints PASS or FAIL against 10 µs) |
| 3, strobe delay | `python tools/analyze.py strobe data/raw/*t3_L0_b*.txt` |
| 6, accelerometer clock | `python tools/analyze.py accel data/raw/*t6*.txt --clock-ppm <Test 0 result>` |

Every time difference is unsigned 32-bit subtraction, `(b - a) mod 2^32`, so the TIM2 wrap every 53.7 s does not break anything.
