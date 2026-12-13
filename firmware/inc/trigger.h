#ifndef __P2_TRIGGER_H
#define __P2_TRIGGER_H

#include "stm32l476xx.h"

#define TRIG_OFF  0
#define TRIG_HW   1
#define TRIG_SW   2

void Trigger_Init(void);
void Trigger_Set(uint32_t hz);
void Trigger_SetSW(uint32_t hz);
void Trigger_Off(void);

extern volatile uint32_t trig_type;
extern volatile uint32_t trig_hz;
extern volatile uint32_t trig_psc;
extern volatile uint32_t trig_arr;

#endif /* __P2_TRIGGER_H */
