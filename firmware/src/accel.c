#include "accel.h"
#include "config.h"
#include <stdio.h>

#define CS_PIN 12

// ICM-42688-P, bank 0
#define REG_DEVICE_CONFIG  0x11
#define REG_INT_CONFIG     0x14
#define REG_INT_STATUS     0x2D
#define REG_PWR_MGMT0      0x4E
#define REG_ACCEL_CONFIG0  0x50
#define REG_INT_CONFIG0    0x63
#define REG_INT_CONFIG1    0x64
#define REG_INT_SOURCE0    0x65
#define REG_WHO_AM_I       0x75

volatile uint32_t t_int[CAPTURE_MAX];
volatile int16_t acc[CAPTURE_MAX];

uint32_t accel_id=0;

static void wait_ticks(uint32_t ticks) {
	uint32_t start = TIM2->CNT;
	while ((TIM2->CNT - start) < ticks);
}

static uint8_t spi_byte(uint8_t b) {
	while ((SPI2->SR & SPI_SR_TXE) == 0);
	*(volatile uint8_t *)&SPI2->DR = b; // 8-bit write, a 32-bit one would send two bytes
	while ((SPI2->SR & SPI_SR_RXNE) == 0);
	return *(volatile uint8_t *)&SPI2->DR;
}

static void spi_end(void) {
	while (SPI2->SR & SPI_SR_BSY);
	GPIOB->BSRR = 1<<CS_PIN;
}

static uint8_t read_reg(uint8_t reg) {
	uint8_t v;
	GPIOB->BSRR = 1<<(CS_PIN+16);
	spi_byte(0x80 | reg);
	v = spi_byte(0);
	spi_end();
	return v;
}

static void write_reg(uint8_t reg, uint8_t v) {
	GPIOB->BSRR = 1<<(CS_PIN+16);
	spi_byte(reg);
	spi_byte(v);
	spi_end();
}

// high byte first
static int16_t read_sample(void) {
	uint8_t hi, lo;
	GPIOB->BSRR = 1<<(CS_PIN+16);
	spi_byte(0x80 | ACCEL_AXIS_REG);
	hi = spi_byte(0);
	lo = spi_byte(0);
	spi_end();
	return (int16_t)((hi<<8) | lo);
}

// PB.13 = SPI2_SCK, PB.14 = SPI2_MISO, PB.15 = SPI2_MOSI, AF5
// PB.12 = CS, GPIO output, idle high
// PB.11 = TIM2_CH4, AF1, data-ready pulse from INT1
// board on 3.3 V only
void Accel_Init(void) {

	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOBEN;

	GPIOB->MODER &= ~(0x3<<(2*13) | 0x3<<(2*14) | 0x3<<(2*15));
	GPIOB->MODER |= (0x2<<(2*13) | 0x2<<(2*14) | 0x2<<(2*15));
	GPIOB->AFR[1] &= ~(0xF<<(4*5) | 0xF<<(4*6) | 0xF<<(4*7));
	GPIOB->AFR[1] |= (0x5<<(4*5) | 0x5<<(4*6) | 0x5<<(4*7)); // AF5 = SPI2

	GPIOB->BSRR = 1<<CS_PIN;
	GPIOB->MODER &= ~(0x3<<(2*CS_PIN));
	GPIOB->MODER |= (0x1<<(2*CS_PIN));
	GPIOB->OTYPER &= ~(1<<CS_PIN);

	GPIOB->MODER &= ~(0x3<<(2*11));
	GPIOB->MODER |= (0x2<<(2*11));
	GPIOB->AFR[1] &= ~(0xF<<(4*3));
	GPIOB->AFR[1] |= (0x1<<(4*3)); // AF1 = TIM2_CH4
	GPIOB->PUPDR &= ~(0x3<<(2*11));
	GPIOB->PUPDR |= (0x2<<(2*11));

	RCC->APB1ENR1 |= RCC_APB1ENR1_SPI2EN;

	// master, mode 0, software CS
	SPI2->CR1 = 0;
	SPI2->CR1 = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | (SPI2_BR<<3);
	// 8-bit frames, RXNE after one byte
	SPI2->CR2 = SPI_CR2_DS_0 | SPI_CR2_DS_1 | SPI_CR2_DS_2 | SPI_CR2_FRXTH;
	SPI2->CR1 |= SPI_CR1_SPE;

	// CC4S = 01, IC4 mapped on TI4 (PB.11), rising edge
	TIM2->CCMR2 &= ~(TIM_CCMR2_CC4S | TIM_CCMR2_IC4F | TIM_CCMR2_IC4PSC);
	TIM2->CCMR2 |= TIM_CCMR2_CC4S_0;
	TIM2->CCER &= ~(TIM_CCER_CC4P | TIM_CCER_CC4NP);
	TIM2->CCER |= TIM_CCER_CC4E;

	wait_ticks(80000); // 1 ms after power-up
	accel_id = read_reg(REG_WHO_AM_I);
	if (accel_id != 0x47)
		return;

	write_reg(REG_DEVICE_CONFIG, 0x01); // soft reset
	wait_ticks(160000);
	write_reg(REG_INT_CONFIG, 0x03);    // INT1 pulsed, push-pull, active high
	write_reg(REG_INT_CONFIG0, 0x20);   // data-ready clears when the data is read
	write_reg(REG_INT_CONFIG1, 0x00);   // 100 us pulse, INT_ASYNC_RESET has to be 0 for INT1 to work
	write_reg(REG_INT_SOURCE0, 0x08);   // data-ready on INT1
	write_reg(REG_ACCEL_CONFIG0, (ACCEL_FS<<5) | ACCEL_ODR);
	write_reg(REG_PWR_MGMT0, 0x03);     // accel low noise, gyro off
	wait_ticks(80000);
}

// ACCEL <n>: n data-ready edges on PB.11, the sample after each one, then dump
// polled from here, not from the TIM2 ISR, so the ISR path isn't loaded
// I,<k>,<t_int>,<a>   a in counts, 16384 per g at +-2 g
// END,0,0,<n_overcapture>
void Accel_Capture(uint32_t n) {
	uint32_t i, n_int=0, n_over=0, last;

	(void)read_reg(REG_INT_STATUS);
	(void)read_sample();
	TIM2->SR = ~(TIM_SR_CC4IF | TIM_SR_CC4OF);
	last = TIM2->CNT;

	while (n_int < n) {
		if (TIM2->SR & TIM_SR_CC4IF) {
			t_int[n_int] = TIM2->CCR4; // clears CC4IF
			acc[n_int] = read_sample();
			n_int++;
			last = TIM2->CNT;
		}
		if (TIM2->SR & TIM_SR_CC4OF) {
			n_over++;
			TIM2->SR = ~TIM_SR_CC4OF;
		}
		if ((TIM2->CNT - last) > ACCEL_TIMEOUT)
			break;
	}

	for (i=0; i<n_int; i++)
		printf("I,%u,%u,%d\n", i, t_int[i], acc[i]);
	printf("END,0,0,%u\n", n_over);
}
