#ifndef __P2_OLED_H
#define __P2_OLED_H

#include "stm32l476xx.h"

void OLED_Init(void);
void OLED_Line(uint32_t row, const char *s);

extern uint32_t oled_ok;

#endif /* __P2_OLED_H */
