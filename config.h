#ifndef __P2_CONFIG_H
#define __P2_CONFIG_H

// every tunable constant lives here, so another bench only changes this file

#define SYSCLK_HZ        80000000U
#define TIMER_CLK_HZ     80000000U  // TIM1 (APB2) and TIM2, TIM6, TIM7 (APB1), both prescalers = 1

#define UART2_BAUD       460800U    // host link through ST-Link

#define TRIG_MIN_HZ      10U
#define TRIG_MAX_HZ      10000U
#define TRIG_DEFAULT_HZ  1000U

#define CAPTURE_MAX      4096U      // events per block
#define LINE_MAX         64U        // longest command line

#define STORM_HZ         20000U     // TIM6 rate for LOAD STORM
#define STORM_MAX_US     40U        // has to stay under one TIM6 period (50 us)

#define OLED_ADDR        0x3C       // 0x3D on some modules
#define I2C_TIMING       0x00702991 // 400 kHz from 80 MHz, use 0x10909CEC for 100 kHz
#define I2C_TIMEOUT      80000U     // 1 ms in TIM2 ticks

// NVIC priorities, lower number = higher priority
#define PRIO_TIM6        0U         // load storm
#define PRIO_TIM2        1U
#define PRIO_USART2      1U         // same level as TIM2 so neither preempts the other
#define PRIO_TIM7        2U         // software trigger

#endif /* __P2_CONFIG_H */
