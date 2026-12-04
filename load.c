#include "load.h"
#include "config.h"
#include "UART.h"

volatile uint32_t load_mode=LOAD_IDLE;
volatile uint32_t load_us=0;
volatile uint32_t storm_ticks=0;

// L0 IDLE:  nothing
// L1 UART:  USART2 sends a dummy pattern by interrupt, one interrupt per byte
// L2, L3 STORM: TIM6 at 20 kHz, the handler spins for <us>
// L4 OLED:  the main loop keeps redrawing the display, polled I2C
// only runs during a capture
void Load_Init(void) {
	RCC->APB1ENR1 |= RCC_APB1ENR1_TIM6EN;

	TIM6->PSC = 0;
	TIM6->ARR = TIMER_CLK_HZ/STORM_HZ - 1;
	TIM6->EGR = TIM_EGR_UG;
	TIM6->SR = 0;

	NVIC_SetPriority(TIM6_DAC_IRQn, PRIO_TIM6);
	NVIC_EnableIRQ(TIM6_DAC_IRQn);
}

void Load_Set(uint32_t mode, uint32_t us) {
	load_mode = mode;
	load_us = us;
	storm_ticks = us * (TIMER_CLK_HZ/1000000);
}

void Load_Start(void) {
	if (load_mode == LOAD_STORM) {
		TIM6->CNT = 0;
		TIM6->SR = 0;
		TIM6->DIER |= TIM_DIER_UIE;
		TIM6->CR1 |= TIM_CR1_CEN;
	}
	else if (load_mode == LOAD_UART) {
		tx_load = 1;
		USART2->CR1 |= USART_CR1_TXEIE;
	}
}

// called from the TIM2 ISR when the capture is full
void Load_Stop(void) {
	TIM6->CR1 &= ~TIM_CR1_CEN;
	TIM6->DIER &= ~TIM_DIER_UIE;
	tx_load = 0; // the USART2 ISR finishes its line, then turns itself off
}

// wait for the dummy pattern to end before the dump
void Load_Wait(void) {
	while (USART2->CR1 & USART_CR1_TXEIE);
	while ((USART2->ISR & USART_ISR_TC) == 0);
}

// busy-wait against TIM2 so the length doesn't depend on the compiler
void TIM6_DAC_IRQHandler(void) {
	uint32_t start = TIM2->CNT;

	TIM6->SR &= ~TIM_SR_UIF;
	while ((TIM2->CNT - start) < storm_ticks);
}
