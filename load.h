#ifndef __P2_LOAD_H
#define __P2_LOAD_H

#include "stm32l476xx.h"

#define LOAD_IDLE   0
#define LOAD_UART   1
#define LOAD_STORM  2
#define LOAD_OLED   3

void Load_Init(void);
void Load_Set(uint32_t mode, uint32_t us);
void Load_Start(void);
void Load_Stop(void);
void Load_Wait(void);

extern volatile uint32_t load_mode;
extern volatile uint32_t load_us;

#endif /* __P2_LOAD_H */
