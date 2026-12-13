# P1 / P2 interface spec

Draft by Team 2 (P2). Both teams agree on this page in week 1 and commit the same version to both repositories. Items marked **TBD** still need P1's answer.

| | |
| --- | --- |
| P1 (slider controller) | Team 1, [raphaelSantore/346_final_group1](https://github.com/raphaelSantore/346_final_group1) |
| P2 (radar trigger and timestamping unit) | Team 2, [shyfricas/engin346-final-project](https://github.com/shyfricas/engin346-final-project) |
| Version | 0.4, Dec 12, 2026 |
| Agreed by | Ahmed Ahmed and Shaliah Fricas (P2), Raphael Santore (P1) |

## Wires between the two boards

Tie every ground first (both boards, the AD2 or function generator, and the logic analyzer), then connect signal wires.

| Signal | P2 pin | Direction | P1 pin | Notes |
| --- | --- | --- | --- | --- |
| Ground | GND | | GND | Shared ground for the link and the encoder tee |
| Link P2 → P1 | PC4 (USART3 TX, AF7) | → | PC5 (USART3 RX, AF7) | Crossed |
| Link P1 → P2 | PC5 (USART3 RX, AF7) | ← | PC4 (USART3 TX, AF7) | Crossed |
| Trigger | PA8 (TIM1_CH1) | → | PB6 (D10, TIM4_CH1) | Same wire that loops back to P2's PA0 and goes to the strobe source. P1 keeps TIM4 free for it |
| Encoder A | PA6 (TIM3_CH1, AF2) | ← | PA0 (TIM2_CH1) | Teed from the rig's encoder, so both boards count the same edges |
| Encoder B | PA7 (TIM3_CH2, AF2) | ← | PA1 (TIM2_CH2) | Teed from the rig's encoder |

The encoder outputs are 5 V push-pull. PA6 and PA7 are FT_la in the STM32L476 datasheet pin table, so they are 5 V tolerant as digital inputs and the encoder connects directly, without a divider (checked by Shaliah, Dec 9).

Only P1's firmware drives the motor. P2 never moves the carriage.

## Link settings

USART3, 115200 baud, 8 data bits, no parity, 1 stop bit, no flow control. Lines are ASCII and end in `\n`.

## Messages

P2 asks, P1 answers. One request gets exactly one reply line.

| From | Line | Meaning |
| --- | --- | --- |
| P2 → P1 | `POS?` | Ask for the current position |
| P1 → P2 | `POS,<t_us>,<enc_counts>,<state>` | Reply, same fields as a P1 telemetry line |

Reply fields:

- `t_us`: P1's TIM5 time in µs (1 MHz, wraps after about 71 minutes)
- `enc_counts`: signed encoder count since home
- `state`: one of `IDLE`, `HOMING`, `ACCEL`, `CRUISE`, `DECEL`, `FAULT`

Example: `POS,18203400,24117,CRUISE`

**TBD:** what P1 sends back for a line it does not recognize (suggestion: `ERR 1 unknown command`, the same as the host link).

## Timing

- P1 receives by interrupt and answers within **10 ms**, even during a move and an OLED redraw.
- P2 timestamps every `POS?` it sends and every reply it gets on TIM2 (12.5 ns ticks) to measure P1's response time.
- Test 7: during a 50 mm/s move, P2 sends `POS?` 1000 times at 20 Hz and reports the distribution and maximum of the response time.

## Joint tests

| Test | What happens | Pass check |
| --- | --- | --- |
| P2 Test 5 / cross-check | Home the carriage, P2 sends `ZERO`, P1 runs a move cruising at 25 mm/s, P2 captures at 100 Hz on the DMA path | Velocity from P2's fit matches P1's telemetry. After the move, P2's count and P1's `POS?` count agree within ±2 counts |
| P2 Test 7 / P1 Test 5 | Link response time during a 50 mm/s move | Every reply within 10 ms |

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | Nov 28, 2026 | First draft from the P1 and P2 handouts |
| 0.2 | Nov 29, 2026 | P1 trigger-in pin: PB6 (D10) |
| 0.3 | Dec 3, 2026 | P2 side implemented: `POS?` waits up to 100 ms for the reply, and P2 timestamps the request, the first reply byte and the end of the line |
| 0.4 | Dec 12, 2026 | Added P1's repository and who agreed the spec |
