# Pin map (final)

NUCLEO-L476RG, 80 MHz. Tie every ground (Nucleo, AD2, P1's board) before connecting any signal wire.

| Signal | Pin (header) | Peripheral / mode | Notes |
| --- | --- | --- | --- |
| Trigger out, hardware | PA8 (D7) | TIM1_CH1, AF1, PWM mode 1 | MOE set in TIM1_BDTR |
| Trigger out, software | PA9 (D8) | GPIO output, toggled by the TIM7 interrupt | Move the PA0 jumper here for TRIGSW |
| Trigger in | PA0 (A0) | TIM2_CH1, AF1, input capture | Jumper from PA8 (or PA9). TIM2 CH2 captures the same pin (CC2S = 10) |
| Strobe in | PB10 (D6) | TIM2_CH3, AF1, input capture | AD2 pattern generator, 0 to 3.3 V, 50 us after PA8 |
| Encoder A | PA6 (D12) | TIM3_CH1, AF2, encoder mode | Teed from the P1 rig. 5 V tolerant (FT_la) as a digital input |
| Encoder B | PA7 (D11) | TIM3_CH2, AF2, encoder mode | Teed from the P1 rig |
| Host UART TX / RX | PA2 / PA3 | USART2, AF7, 460800 8N1 | ST-Link virtual COM port |
| P1 link TX / RX | PC4 / PC5 | USART3, AF7, 115200 8N1 | Crossed to P1's PC5 / PC4 |
| To P1's board | P1 PB6 (D10) | P1's trigger-in | From the PA8 wire |
| OLED SCL / SDA | PB8 (D15) / PB9 (D14) | I2C1, AF4, open-drain, 400 kHz | SSD1306 at 0x3C |
| Accel SCK / MISO / MOSI | PB13 / PB14 / PB15 | SPI2, AF5, 625 kHz | ICM-42688-P, 3.3 V only |
| Accel CS | PB12 | GPIO output, idle high | |
| Accel INT1 (data ready) | PB11 | TIM2_CH4, AF1, input capture | |
| AD2 trigger in | AD2 T1 | from PA8 | Starts the strobe pulse |

Every pin and timer setting that a bench might change is in `firmware/inc/config.h`.
