#include "trigger.h"
#include "config.h"

#define SW_PIN 9

volatile uint32_t trig_type=TRIG_OFF;
volatile uint32_t trig_hz=0;
volatile uint32_t trig_psc=0;
volatile uint32_t trig_arr=0;

// PA.8 (D7) = TIM1_CH1, AF1, hardware trigger out
// PA.9 (D8) = GPIO output, software trigger out, toggled by TIM7
void Trigger_Init(void) {

	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN;

	GPIOA->MODER &= ~(0x3<<(2*8));
	GPIOA->MODER |= (0x2<<(2*8)); // Alternate Function Mode
	GPIOA->AFR[1] &= ~(0xF<<(4*0));
	GPIOA->AFR[1] |= (0x1<<(4*0)); // AF1 = TIM1_CH1
	GPIOA->OSPEEDR |= (0x3<<(2*8));
	GPIOA->PUPDR &= ~(0x3<<(2*8));

	GPIOA->MODER &= ~(0x3<<(2*SW_PIN));
	GPIOA->MODER |= (0x1<<(2*SW_PIN)); // Output Mode
	GPIOA->OTYPER &= ~(1<<SW_PIN);
	GPIOA->OSPEEDR |= (0x3<<(2*SW_PIN));
	GPIOA->PUPDR &= ~(0x3<<(2*SW_PIN));
	GPIOA->BSRR = 1<<(SW_PIN+16);

	RCC->APB2ENR |= RCC_APB2ENR_TIM1EN;

	TIM1->CR1 &= ~TIM_CR1_DIR;
	TIM1->CR1 |= TIM_CR1_ARPE; // new ARR only takes effect at the next update

	TIM1->CCMR1 &= ~(TIM_CCMR1_CC1S | TIM_CCMR1_OC1M);
	TIM1->CCMR1 |= TIM_CCMR1_OC1M_2; // 0100 = force inactive until TRIG
	TIM1->CCMR1 |= TIM_CCMR1_OC1PE;

	TIM1->CCER &= ~TIM_CCER_CC1P; // active high
	TIM1->CCER |= TIM_CCER_CC1E;

	TIM1->BDTR |= TIM_BDTR_MOE; // without MOE the pin stays idle

	RCC->APB1ENR1 |= RCC_APB1ENR1_TIM7EN;
	NVIC_SetPriority(TIM7_IRQn, PRIO_TIM7);
	NVIC_EnableIRQ(TIM7_IRQn);
}

// f = 80MHz / ((PSC+1)(ARR+1))
// look for a PSC that divides exactly first, otherwise take the first one that fits in 16 bits
// returns ARR+1
static uint32_t find_psc_arr(uint32_t hz) {
	uint32_t psc, counts;
	uint32_t best_psc=0xFFFFFFFF, best_counts=0;

	for (psc=0; psc<=0xFFFF; psc++) {
		// past this hz*(psc+1) overflows 32 bits, and counts is under 1 anyway
		if (hz > TIMER_CLK_HZ/(psc+1))
			break;
		counts = (TIMER_CLK_HZ + hz*(psc+1)/2) / (hz*(psc+1));
		if (counts > 0x10000 || counts < 2)
			continue;
		if (best_psc == 0xFFFFFFFF) {
			best_psc = psc;
			best_counts = counts;
		}
		if (counts*(psc+1)*hz == TIMER_CLK_HZ) {
			best_psc = psc;
			best_counts = counts;
			break;
		}
	}

	trig_psc = best_psc;
	trig_arr = best_counts - 1;
	return best_counts;
}

void Trigger_Set(uint32_t hz) {
	uint32_t counts;

	Trigger_Off();
	counts = find_psc_arr(hz);

	TIM1->PSC = trig_psc;
	TIM1->ARR = trig_arr;
	TIM1->CCR1 = counts/2; // 50% duty
	TIM1->CNT = 0;
	TIM1->EGR = TIM_EGR_UG; // load PSC and ARR now

	TIM1->CCMR1 &= ~TIM_CCMR1_OC1M;
	TIM1->CCMR1 |= TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2; // 0110 = PWM mode 1

	TIM1->CR1 |= TIM_CR1_CEN;
	trig_hz = hz;
	trig_type = TRIG_HW;
}

// TIM7 interrupts at 2*hz and the ISR toggles PA.9, so one rising edge per period
void Trigger_SetSW(uint32_t hz) {

	Trigger_Off();
	find_psc_arr(2*hz);

	TIM7->PSC = trig_psc;
	TIM7->ARR = trig_arr;
	TIM7->CNT = 0;
	TIM7->EGR = TIM_EGR_UG;
	TIM7->SR = 0;
	TIM7->DIER |= TIM_DIER_UIE;
	TIM7->CR1 |= TIM_CR1_CEN;
	trig_hz = hz;
	trig_type = TRIG_SW;
}

void Trigger_Off(void) {
	TIM1->CR1 &= ~TIM_CR1_CEN;
	TIM1->CCMR1 &= ~TIM_CCMR1_OC1M;
	TIM1->CCMR1 |= TIM_CCMR1_OC1M_2; // force low

	TIM7->CR1 &= ~TIM_CR1_CEN;
	TIM7->DIER &= ~TIM_DIER_UIE;
	GPIOA->BSRR = 1<<(SW_PIN+16);

	trig_hz = 0;
	trig_type = TRIG_OFF;
}

void TIM7_IRQHandler(void) {
	TIM7->SR &= ~TIM_SR_UIF;

	// BSRR so a TIM2 interrupt in between can't undo its own pin write
	if (GPIOA->ODR & (1<<SW_PIN))
		GPIOA->BSRR = 1<<(SW_PIN+16);
	else
		GPIOA->BSRR = 1<<SW_PIN;
}
