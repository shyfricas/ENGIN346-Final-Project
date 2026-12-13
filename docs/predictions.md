# Predictions

The handout asks for the Test 1 and L4 predictions to be written before measuring. This file collects them in one place. When each one was first written is listed with it, so it can be checked against the dates of the dumps in `data/raw`.

## Test 1, trigger period jitter

First written in our Week 2 report (submitted Nov 29, 2026, from the timing model in the report's appendix), and again in `docs/test_plan.md`, commit 806598c (Dec 4). Test 1 was measured on Dec 5 (`data/raw/20261205_*_t1_*`).

- **Hardware trigger.** TIM1 and TIM2 run from the same 80 MHz clock, so every period is exactly 80,000 ticks under every load: one bar in the histogram, standard deviation 0, peak-to-peak 0. Clock error moves both timers together, so the board cannot see it.
- **Software trigger, L0.** Each edge waits for the TIM7 interrupt, so it shows interrupt entry jitter, tens of ns.
- **Software trigger, L1.** UART load adds up to one USART2 interrupt to some edges, the largest spread.
- **Software trigger, L2 and L3.** TIM6 (storm) and TIM7 share the clock and TIM6's period divides TIM7's, so the storm adds a constant delay that cancels in the period, not spread.

Measured (Dec 5): hardware std 0 and p-p 0 under L0 to L3; software std 1.61, 200.98, 0.96 and 1.56 ns (p-p 125, 1712.5, 100 and 100 ns) for L0 to L3. All four agree.

## Test 2 under L4 (OLED)

Written in `docs/test_plan.md`, commit 806598c (Dec 4). The L4 cells were measured on Dec 3 (`data/raw/20261203_*_t2_*_L4_*`), so this one was not written before measuring.

- The I2C driver is polled from the main loop, the lowest priority. It adds no interrupt, so neither path should move. At most the DMA path may pick up a few cycles from sharing the APB1 bus with I2C1.

Measured: DMA median 125 ns, p99.9 150 ns (+1 to 3 ticks over L0); ISR median 262.5 ns, p99.9 287.5 ns (+2 ticks). Agrees.

## Test 3 and the Week 2 record counts (not run)

- **Test 3.** The strobe is latched in hardware by TIM2 CH3, so load cannot move it: L0 and L3 should both match Week 1, 50.104 us corrected for the clock, about 8 ns standard deviation.
- **Record counts.** CAPTURE 4096 at 1 kHz should give 4096 triggers and 4095 strobes, matching the AD2's edge counts.
