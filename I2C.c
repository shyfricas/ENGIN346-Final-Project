#include "I2C.h"
#include "config.h"

// PB.8 = I2C1_SCL (AF4), PB.9 = I2C1_SDA (AF4), open-drain
// polled, master write only. TIM2 has to be running for the timeouts

void I2C1_Init(void) {
	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOBEN;

	GPIOB->MODER &= ~(0x3<<(2*8) | 0x3<<(2*9));
	GPIOB->MODER |= (0x2<<(2*8) | 0x2<<(2*9));
	GPIOB->AFR[1] &= ~(0xF<<(4*0) | 0xF<<(4*1));
	GPIOB->AFR[1] |= (0x4<<(4*0) | 0x4<<(4*1));
	GPIOB->OTYPER |= (1<<8 | 1<<9);
	GPIOB->OSPEEDR |= (0x3<<(2*8) | 0x3<<(2*9));
	GPIOB->PUPDR &= ~(0x3<<(2*8) | 0x3<<(2*9));
	GPIOB->PUPDR |= (0x1<<(2*8) | 0x1<<(2*9)); // weak pull-ups, the module's own are stronger

	RCC->APB1ENR1 |= RCC_APB1ENR1_I2C1EN;
	RCC->CCIPR &= ~RCC_CCIPR_I2C1SEL; // 00 = PCLK1, 80 MHz

	RCC->APB1RSTR1 |= RCC_APB1RSTR1_I2C1RST;
	RCC->APB1RSTR1 &= ~RCC_APB1RSTR1_I2C1RST;

	I2C1->CR1 &= ~I2C_CR1_PE;
	I2C1->TIMINGR = I2C_TIMING;
	I2C1->CR1 |= I2C_CR1_PE;
}

// 1 = flag set, 0 = NACK or timeout
static int wait_flag(uint32_t flag) {
	uint32_t start = TIM2->CNT;

	while ((I2C1->ISR & flag) == 0) {
		if (I2C1->ISR & I2C_ISR_NACKF)
			return 0;
		if ((TIM2->CNT - start) > I2C_TIMEOUT)
			return 0;
	}
	return 1;
}

static void recover(void) {
	if (I2C1->ISR & I2C_ISR_NACKF) {
		// hardware already sent STOP after the NACK
		wait_flag(I2C_ISR_STOPF);
		I2C1->ICR = I2C_ICR_NACKCF | I2C_ICR_STOPCF;
	} else {
		// stuck bus, PE off and on resets the peripheral
		I2C1->CR1 &= ~I2C_CR1_PE;
		while (I2C1->CR1 & I2C_CR1_PE);
		I2C1->CR1 |= I2C_CR1_PE;
	}
}

// n <= 255, returns 0 when every byte was ACKed
int I2C_SendData(uint8_t addr, uint8_t *buf, uint32_t n) {
	uint32_t i;

	I2C1->ICR = I2C_ICR_NACKCF | I2C_ICR_STOPCF;

	// RELOAD = 0, AUTOEND = 0, write
	I2C1->CR2 = ((uint32_t)addr<<1 & I2C_CR2_SADD) | (n<<16 & I2C_CR2_NBYTES) | I2C_CR2_START;

	for (i=0; i<n; i++) {
		if (!wait_flag(I2C_ISR_TXIS)) {
			recover();
			return -1;
		}
		I2C1->TXDR = buf[i];
	}

	if (!wait_flag(I2C_ISR_TC)) {
		recover();
		return -1;
	}

	I2C1->CR2 |= I2C_CR2_STOP;
	wait_flag(I2C_ISR_STOPF);
	I2C1->ICR = I2C_ICR_STOPCF;
	return 0;
}
