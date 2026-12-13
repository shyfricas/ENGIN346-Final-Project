#include "encoder.h"
#include "config.h"

// PA.6 (D12) = TIM3_CH1, AF2, encoder A
// PA.7 (D11) = TIM3_CH2, AF2, encoder B
// teed from the P1 rig, so both boards count the same edges
void Encoder_Init(void) {

	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN;

	GPIOA->MODER &= ~(0x3<<(2*6) | 0x3<<(2*7));
	GPIOA->MODER |= (0x2<<(2*6) | 0x2<<(2*7)); // Alternate Function Mode
	GPIOA->AFR[0] &= ~(0xF<<(4*6) | 0xF<<(4*7));
	GPIOA->AFR[0] |= (0x2<<(4*6) | 0x2<<(4*7)); // AF2 = TIM3
	GPIOA->PUPDR &= ~(0x3<<(2*6) | 0x3<<(2*7));

	RCC->APB1ENR1 |= RCC_APB1ENR1_TIM3EN;

	TIM3->CR1 &= ~TIM_CR1_CEN;
	TIM3->PSC = 0;
	TIM3->ARR = 0xFFFF;

	// CC1S = 01, CC2S = 01, each input on its own pin, with a filter
	TIM3->CCMR1 &= ~(TIM_CCMR1_CC1S | TIM_CCMR1_CC2S | TIM_CCMR1_IC1F | TIM_CCMR1_IC2F);
	TIM3->CCMR1 |= TIM_CCMR1_CC1S_0 | TIM_CCMR1_CC2S_0;
	TIM3->CCMR1 |= (ENC_FILTER<<4) | (ENC_FILTER<<12);
	TIM3->CCER &= ~(TIM_CCER_CC1P | TIM_CCER_CC1NP | TIM_CCER_CC2P | TIM_CCER_CC2NP);

	// SMS = 011, count on both edges of A and B
	TIM3->SMCR &= ~TIM_SMCR_SMS;
	TIM3->SMCR |= TIM_SMCR_SMS_0 | TIM_SMCR_SMS_1;

	TIM3->CNT = 0;
	TIM3->CR1 |= TIM_CR1_CEN;
}

// send with the carriage at home
void Encoder_Zero(void) {
	TIM3->CNT = 0;
}
