#ifndef __P2_ACCEL_H
#define __P2_ACCEL_H

#include "stm32l476xx.h"

void Accel_Init(void);
void Accel_Capture(uint32_t n);

extern uint32_t accel_id;

#endif /* __P2_ACCEL_H */
