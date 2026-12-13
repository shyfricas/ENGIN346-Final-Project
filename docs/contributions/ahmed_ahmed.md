# Ahmed Ahmed

Draft from the commit history. Rewrite it in your own words, keep it to one page, and fill in the two sections marked below.

## What I owned

- Week 1 firmware: 80 MHz clock, USART2 at 460800, TIM1 hardware trigger on PA8 (exact PSC/ARR, MOE), TIM2 time base and capture (`SysClock.c`, `UART.c`, `trigger.c`, `capture.c`).
- Week 3 encoder latch on both paths: CC2S = 10 so one PA0 edge raises two DMA requests, DMA1 ch5/ch7/ch1 from the RM0351 table, the ISR path, TIM3 encoder mode, ZERO, PATH and LATENCY (`capture.c`, `encoder.c`, `cmd.c`, `config.h`).
- Tests: Week 1 rates and strobe, Test 0, Test 2 (all 10 cells), Test 6.
- Report: the final report; presentation slides 1 to 9.

## What I helped with

- Merged the Week 2 pull requests (#1 host tools, #2 Week 2 firmware).
- P1 interface spec: P1 trigger-in on PB6.

## Commits that show my work

- [d646cb4](https://github.com/shyfricas/ENGIN346-Final-Project/commit/d646cb4175165d72a4bc4cc7be879c38e795f50d) Week 1 firmware: TIM1 trigger, TIM2 timestamps, UART commands
- [fe2923d](https://github.com/shyfricas/ENGIN346-Final-Project/commit/fe2923d0bdd1e92db032a46890167af040a6964e) Week 3: encoder latch, DMA and ISR paths, LATENCY
- [db79412](https://github.com/shyfricas/ENGIN346-Final-Project/commit/db794121b05f6d7845f0b207432e2ed0f0eecb62) Bench results from the Dec 3 session (44 dumps)
- [0dd7951](https://github.com/shyfricas/ENGIN346-Final-Project/commit/0dd7951942a643a26ffab6c777cb62662b8a0450) Spec: P1 trigger-in on PB6

## A bug I found and fixed

_(Fill in: the symptom, how you found the cause, and the fix.)_

## The part of the system I understand least

_(Fill in.)_
