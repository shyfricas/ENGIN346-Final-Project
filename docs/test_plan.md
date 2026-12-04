# Test plan

Everyone runs their part on their own Nucleo and AD2 at the same time. Only Ahmed has the accelerometer, so Test 6 runs on his board, after his Test 0 (the accelerometer result is corrected by that same board's clock error). Only Tests 5 and 7 need the P1 rig, so they happen in one joint session with the P1 team.

## Before you start (everyone)

1. Get the merged firmware and flash it:
   - Windows: `git switch main`, `git pull`, open `project.uvprojx` in Keil, Build (F7), Download (F8).
   - Mac: `git switch main`, `git pull`, then drag `project.hex` (from your zip, or from a Windows teammate's `Objects/` folder) onto the `NOD_L476RG` drive.
2. `pip install pyserial numpy matplotlib`
3. Find your COM port: Device Manager on Windows (STMicroelectronics STLink Virtual COM Port), `ls /dev/tty.usbmodem*` on a Mac.
4. Close Tera Term before running a script. Only one program can hold the port.
5. Tie every ground first (Nucleo, AD2, P1's board), then connect signal wires.

The strobe for every test that uses one: AD2 output (0 to 3.3 V, check on the scope first) into PB10, one pulse 50 µs after each rising edge of PA8. Wire PA8 to the AD2 trigger input as well.

Every run goes through `tools/run_tests.py`, so every dump in `data/raw/` keeps its date, commands, `STAT?` reply and firmware commit. Do not rename the files.

## Who runs what

| Person | Tests | Wiring | About |
| --- | --- | --- | --- |
| Ahmed | `w1` (Week 1 rates and strobe), `t0` (clock check), `t2` (pairing latency, 10 cells), `t6` (accelerometer) and the accelerometer checkoff | PA8 to PA0, AD2 on PA8, strobe into PB10, OLED (for the L4 cells), accelerometer on SPI2 and PB11 | 1.5 h |
| Sidi | `t1` (trigger jitter, 8 cells), `t4` (rate limit) | PA8 to PA0, then PA9 to PA0 for SW. Strobe unplugged for `t4` | 1 h |
| Murad | `w2` (count check), OLED checkoff, `t3` (strobe delay), then `t7` at the P1 session | PA8 to PA0, strobe into PB10, AD2 logic analyzer on PA8 and PB10 | 1 h + P1 session |
| Shaliah | DMA/ISR checkoff, the PA6/PA7 5 V check, `t5` at the P1 session, then the report tables | Encoder tee on PA6/PA7, link on PC4/PC5 | P1 session + 30 min |

If Ahmed has no OLED, Murad runs the L4 cells: `python tools/run_tests.py --port COMx t2 --only L4`.

## Commands

```
python tools/run_tests.py --port COM5 w1
python tools/run_tests.py --port COM5 t0
python tools/run_tests.py --port COM5 t2
```

The script tells you when to change a jumper and asks for AD2 readings. To redo one cell, add `--only`, for example `--only isr_L3`.

## Predictions (write these before measuring)

- **Test 1, hardware trigger.** TIM1 and TIM2 run from the same 80 MHz clock, so every period should be exactly 80000 ticks under every load: one bar in the histogram, standard deviation 0, peak-to-peak 0. Clock error moves both timers together, so the board can't see it.
- **Test 1, software trigger.** Each edge waits for the TIM7 interrupt, so it shows interrupt entry jitter (tens of ns) at L0. UART load adds up to one USART2 interrupt. In the simulation the storm phase-locked to TIM7 (TIM6's 4000-tick period divides TIM7's 40000), so L2/L3 may add a constant delay, not spread.
- **Test 2, L4.** Our I2C driver is polled from the main loop, the lowest priority. It adds no interrupts, so neither path should move. At most the DMA path may pick up a few cycles from sharing the APB1 bus with I2C1.

## Week 3 checkoffs

| Item | Who shows the TA |
| --- | --- |
| DMA and ISR paths working; `ZERO`, `CAPTURE` and `LATENCY` give sane numbers | Shaliah (`PATH DMA`, `CAPTURE 10`, move the carriage by hand or spin the encoder, the count changes; `LATENCY 10` gives small lat values) |
| Test 5 run with the P1 team | Shaliah |
| Accelerometer: `WHOAMI?` reads 0x47, 4096 data-ready edges with no overcapture | Ahmed (`t6`, END line ends in 0) |
| `POS?` answered by P1's board during a move | Murad |

## P1 session (Shaliah and Murad, one P2 board)

1. Shaliah confirms in the STM32L476 datasheet pin table that PA6 and PA7 are 5 V tolerant (FT). If not, use P1's divider.
2. Grounds first. Encoder A to PA6, B to PA7 (teed), PC4 to P1's PC5, PC5 to P1's PC4, PA8 to P1's PB6.
3. `POS?` from Tera Term. Check the reply before the tests.
4. `t5`: P1 homes the carriage, then Enter, then P1 starts the 25 mm/s move. If the count falls as the carriage moves away from home, swap A and B and redo.
5. `t7`: P1 runs 50 mm/s moves back and forth for 50 s.
6. P2 never drives the motor. Only P1's firmware moves the carriage.

## After testing

Commit your dumps. Windows cmd:

```
cd /d "<your clone>"
git pull
git add data/raw
git commit -m "Test <n> raw dumps"
git push
```

Mac Terminal: the same, with `cd "<your clone>"` on the first line.

If GitHub refuses the push to main, push a branch instead (`git switch -c data-<name>`, `git push -u origin data-<name>`) and open a pull request.

Then Shaliah runs `python tools/analyze.py summary t1`, `summary t2` and `summary t3` for the report tables.
