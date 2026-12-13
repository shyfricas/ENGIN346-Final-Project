# Ahmed Ahmed

## What I owned

- **Week 1 firmware.** The 80 MHz clock, USART2 at 460800 and the command line (`SysClock.c`, `UART.c`), the TIM1 hardware trigger on PA8 (`trigger.c`) and the TIM2 time base with trigger and strobe capture (`capture.c`). The trigger picks the first PSC that divides 80 MHz exactly, so the rate error from PSC/ARR is 0 ppm at every rate, and it sets MOE or PA8 stays idle.
- **Week 3 encoder latch, both paths.** TIM3 in encoder mode on PA6/PA7 (`encoder.c`). For the DMA path I set CC2S = 10 so one PA0 edge raises two DMA requests, and took the channels from the RM0351 table: ch5 copies CCR1, ch7 copies TIM3->CNT, ch1 copies CCR3. The accelerometer's CH4 request would also land on ch7, so I left it to the main loop. The ISR path reads CNT, then TIM3->CNT, then CCR1. I added `ZERO`, `PATH` and `LATENCY`, which points ch7 at TIM2->CNT so the board measures its own latency.
- **Tests on my board, Dec 3.** Week 1 rates and strobe, Test 0 (1001.12 Hz, +1120 ppm), all 10 cells of Test 2 (DMA 112.5 to 150 ns, ISR up to 1.86 µs, all pass) and Test 6 (992.637 µs, −7363 ppm).
- **Report and slides.** I put together the overall final report, the Week 2 report, and presented slides 1 to 9.

## What I helped with

- Merged the Week 2 pull requests (host tools and Week 2 firmware) and moved the repo into the graded layout.
- Agreed the trigger pin with P1 (their PB6) and added it to the interface spec.

## Commits that show my work

- [d646cb4](https://github.com/shyfricas/ENGIN346-Final-Project/commit/d646cb4175165d72a4bc4cc7be879c38e795f50d) Week 1 firmware: TIM1 trigger, TIM2 timestamps, UART commands
- [fe2923d](https://github.com/shyfricas/ENGIN346-Final-Project/commit/fe2923d0bdd1e92db032a46890167af040a6964e) Week 3: encoder latch, DMA and ISR paths, LATENCY
- [db79412](https://github.com/shyfricas/ENGIN346-Final-Project/commit/db794121b05f6d7845f0b207432e2ed0f0eecb62) Bench results from my Dec 3 session (44 dumps)
- [0dd7951](https://github.com/shyfricas/ENGIN346-Final-Project/commit/0dd7951942a643a26ffab6c777cb62662b8a0450) Interface spec: P1 trigger-in on PB6

## A bug I found and fixed

**Symptom.** On the bench on Dec 3, `TRIG 1000` worked but `STAT?` came back `ERR 1 unknown command`, even though the new firmware was flashed. The same error appears on two `POS?` lines in the Dec 9 link screenshots.

**Cause.** I had fixed a typo with Backspace in Tera Term. My USART2 receive handler stores every byte until CR or LF, so the Backspace went into the line as a real character: the board received `STA<BS>T?`, which matches no command. Retyping `STAT?` without correcting anything worked, which confirmed it.

**Fix.** On the bench: never correct a line, press Enter and retype. In the code, the handler should treat 0x08 and 0x7F as "remove the last character".

## The part of the system I understand least

The I2C1 timing value in Murad's OLED driver, `I2C_TIMING 0x00702991`. I know it gives 400 kHz from the 80 MHz clock, but not how its fields (prescaler, setup and hold delays, SCL high and low periods) were chosen from the reference manual.
