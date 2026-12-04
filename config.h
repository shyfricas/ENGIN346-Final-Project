#ifndef __P2_CONFIG_H
#define __P2_CONFIG_H

// every tunable constant lives here, so another bench only changes this file

#define SYSCLK_HZ        80000000U
#define TIMER_CLK_HZ     80000000U  // TIM1 (APB2) and TIM2, TIM3, TIM6, TIM7 (APB1), both prescalers = 1

#define UART2_BAUD       460800U    // host link through ST-Link

#define TRIG_MIN_HZ      10U
#define TRIG_MAX_HZ      10000U     // spec range, and the limit for TRIGSW
#define TRIG_TEST_MAX_HZ 5120000U   // TRIG only, Test 4 goes past 10 kHz on purpose
#define TRIG_DEFAULT_HZ  1000U

#define CAPTURE_MAX      4096U      // events per block
#define LINE_MAX         64U        // longest command line

#define STORM_HZ         20000U     // TIM6 rate for LOAD STORM
#define STORM_MAX_US     40U        // has to stay under one TIM6 period (50 us)

#define ENC_FILTER       3U         // TIM3 input filter, 0011 = 8 samples at 80 MHz (100 ns)

#define OLED_ADDR        0x3C       // 0x3D on some modules
#define I2C_TIMING       0x00702991 // 400 kHz from 80 MHz, use 0x10909CEC for 100 kHz
#define I2C_TIMEOUT      80000U     // 1 ms in TIM2 ticks

#define SPI2_BR          6U         // 80 MHz / 128 = 625 kHz, stays under 1 MHz on the moving cable
#define ACCEL_ODR        0x06U      // ACCEL_CONFIG0 ODR, 0110 = 1 kHz
#define ACCEL_FS         0x03U      // ACCEL_CONFIG0 FS, 011 = +-2 g, 16384 counts per g
#define ACCEL_AXIS_REG   0x1FU      // along-rail axis: 0x1F = X, 0x21 = Y, 0x23 = Z
#define ACCEL_TIMEOUT    8000000U   // 100 ms in TIM2 ticks

#define LINK_BAUD        115200U    // USART3 to P1's board
#define LINK_PERIOD      4000000U   // 50 ms in TIM2 ticks, LINK sends POS? at 20 Hz
#define LINK_TIMEOUT     8000000U   // 100 ms, P1 has to answer within 10 ms
#define LINK_MAX         10000U     // most requests for one LINK

// NVIC priorities, lower number = higher priority
#define PRIO_TIM6        0U         // load storm
#define PRIO_TIM2        1U
#define PRIO_USART2      1U         // same level as TIM2 so neither preempts the other
#define PRIO_DMA1        1U         // end of a DMA capture
#define PRIO_TIM7        2U         // software trigger

#endif /* __P2_CONFIG_H */
