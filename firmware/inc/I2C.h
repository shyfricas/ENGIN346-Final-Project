#ifndef __P2_I2C_H
#define __P2_I2C_H

#include "stm32l476xx.h"

void I2C1_Init(void);
int I2C_SendData(uint8_t addr, uint8_t *buf, uint32_t n);

#endif /* __P2_I2C_H */
