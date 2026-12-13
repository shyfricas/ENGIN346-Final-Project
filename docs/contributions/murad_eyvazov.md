# Murad Eyvazov

## What I owned

- Polled I2C1 driver with a 1 ms timeout and the SSD1306 status screen (`I2C.c`, `OLED.c`).
- TRIGSW and LOAD commands, L4 OLED load.
- P1 link on USART3: POS? and LINK (`link.c`).
- Tests: OLED checkoff, Test 7 with P1.
- Presentation slides 14 to 18.

## What I helped with

- Week 2 command parser changes (`cmd.c`, `main.c`).

## Commits that show my work

- [45146d6](https://github.com/shyfricas/ENGIN346-Final-Project/commit/45146d6f5e4c04b81f2f9becf5c128cc0f13a3b3) Week 2: OLED status, TRIGSW and LOAD commands
- [bc95360](https://github.com/shyfricas/ENGIN346-Final-Project/commit/bc95360695291c7ba2d1d1c4ec2ee94b87ffb6f9) Week 3: P1 link on USART3, POS? and LINK, load L4

## A bug I found and fixed

**Symptom.** With the OLED unplugged, or the wrong address, the first screen update froze the firmware. The command line stopped answering because the I2C code waited forever for the TXIS flag.

**Cause.** My first version of the driver only waited on the flag. A NACK or a stuck SDA line never sets it, so the loop never ended.

**Fix.** Every wait now has a 1 ms limit, measured with TIM2, and it also stops early on a NACK. After a failure, `recover()` clears the NACK and waits for the STOP. If the bus is stuck, it switches the peripheral off and on. The draw call returns an error instead of hanging. The catch is that TIM2 must be running, or the timeout never fires, so it is started before the first OLED call.

## The part of the system I understand least

The I2C timing value `0x00702991` in the OLED driver. I decoded it into its fields (PRESC 0, SCLDEL 7, SDADEL 0, SCLH 41, SCLL 145). With the 80 MHz clock that gives about 400 kHz. I used the value from ST's example and checked that the OLED works with it. What I don't understand well is how the setup and hold delays (SCLDEL, SDADEL) are chosen from the rise and fall times, and why SCLL is so much longer than SCLH.
