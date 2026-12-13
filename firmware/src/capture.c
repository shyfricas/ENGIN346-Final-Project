#include "capture.h"
#include "load.h"
#include <stdio.h>
#include <stdlib.h>

#define DEBUG_PIN 10

volatile uint32_t t_trig[CAPTURE_MAX];
volatile uint32_t t_x[CAPTURE_MAX];    // TIM3->CNT for CAPTURE, TIM2->CNT for LATENCY
volatile uint32_t t_strobe[CAPTURE_MAX];

volatile uint32_t n_trig=0;
volatile uint32_t n_strobe=0;
volatile uint32_t n_target=0;
volatile uint32_t n_overcapture=0;
volatile uint32_t cap_state=CAP_IDLE;
volatile uint32_t cap_path=PATH_ISR;
volatile uint32_t cap_latency=0;

uint32_t lat_ok=0;
uint32_t lat_med=0;
uint32_t lat_max=0;

// TIM2 is the one time base: 32-bit, 80 MHz, 12.5 ns per tick, wraps after 53.7 s
// PA.0 (A0)  = TIM2_CH1, AF1, trigger in (jumper from PA.8), CH2 captures the same pin
// PB.10 (D6) = TIM2_CH3, AF1, strobe in from the AD2
// PA.10 (D2) = debug pin, toggled at TIM2 ISR entry for the scope
void Capture_Init(void) {

	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN | RCC_AHB2ENR_GPIOBEN;

	GPIOA->MODER &= ~(0x3<<(2*0));
	GPIOA->MODER |= (0x2<<(2*0));
	GPIOA->AFR[0] &= ~(0xF<<(4*0));
	GPIOA->AFR[0] |= (0x1<<(4*0));
	GPIOA->PUPDR &= ~(0x3<<(2*0));
	GPIOA->PUPDR |= (0x2<<(2*0)); // pull-down so an unplugged jumper reads low

	GPIOB->MODER &= ~(0x3<<(2*10));
	GPIOB->MODER |= (0x2<<(2*10));
	GPIOB->AFR[1] &= ~(0xF<<(4*2));
	GPIOB->AFR[1] |= (0x1<<(4*2));
	GPIOB->PUPDR &= ~(0x3<<(2*10));
	GPIOB->PUPDR |= (0x2<<(2*10));

	GPIOA->MODER &= ~(0x3<<(2*DEBUG_PIN));
	GPIOA->MODER |= (0x1<<(2*DEBUG_PIN));
	GPIOA->OTYPER &= ~(1<<DEBUG_PIN);
	GPIOA->OSPEEDR |= (0x3<<(2*DEBUG_PIN));

	RCC->APB1ENR1 |= RCC_APB1ENR1_TIM2EN;

	TIM2->CR1 &= ~TIM_CR1_DIR;
	TIM2->PSC = 0;
	TIM2->ARR = 0xFFFFFFFF;

	// CC1S = 01, IC1 mapped on TI1 (PA.0)
	// CC2S = 10, IC2 also mapped on TI1, so the same edge raises two DMA requests
	TIM2->CCMR1 &= ~(TIM_CCMR1_CC1S | TIM_CCMR1_IC1F | TIM_CCMR1_IC1PSC);
	TIM2->CCMR1 &= ~(TIM_CCMR1_CC2S | TIM_CCMR1_IC2F | TIM_CCMR1_IC2PSC);
	TIM2->CCMR1 |= TIM_CCMR1_CC1S_0 | TIM_CCMR1_CC2S_1;

	// CC3S = 01, IC3 mapped on TI3 (PB.10)
	TIM2->CCMR2 &= ~(TIM_CCMR2_CC3S | TIM_CCMR2_IC3F | TIM_CCMR2_IC3PSC);
	TIM2->CCMR2 |= TIM_CCMR2_CC3S_0;

	// rising edge on all three
	TIM2->CCER &= ~(TIM_CCER_CC1P | TIM_CCER_CC1NP | TIM_CCER_CC2P | TIM_CCER_CC2NP);
	TIM2->CCER &= ~(TIM_CCER_CC3P | TIM_CCER_CC3NP);
	TIM2->CCER |= TIM_CCER_CC1E | TIM_CCER_CC2E | TIM_CCER_CC3E;

	TIM2->EGR = TIM_EGR_UG;
	TIM2->SR = 0;
	TIM2->CR1 |= TIM_CR1_CEN;

	NVIC_SetPriority(TIM2_IRQn, PRIO_TIM2);
	NVIC_EnableIRQ(TIM2_IRQn);

	// DMA1 request 4 = TIM2: channel 1 = CH3, channel 5 = CH1, channel 7 = CH2 or CH4
	// so CH4 (accelerometer) can't use DMA while CH2 does
	RCC->AHB1ENR |= RCC_AHB1ENR_DMA1EN;
	DMA1_CSELR->CSELR &= ~(DMA_CSELR_C1S | DMA_CSELR_C5S | DMA_CSELR_C7S);
	DMA1_CSELR->CSELR |= (4<<0) | (4<<16) | (4<<24);

	NVIC_SetPriority(DMA1_Channel7_IRQn, PRIO_DMA1);
	NVIC_EnableIRQ(DMA1_Channel7_IRQn);
}

// peripheral to memory, 32 bits both sides, very high priority
// CCR can't be changed while the channel is on, so it is written whole here
static void dma_start(DMA_Channel_TypeDef *ch, volatile uint32_t *from, volatile uint32_t *to, uint32_t n, uint32_t tcie) {
	ch->CCR &= ~DMA_CCR_EN;
	ch->CPAR = (uint32_t)from;
	ch->CMAR = (uint32_t)to;
	ch->CNDTR = n;
	ch->CCR = DMA_CCR_MINC | DMA_CCR_PSIZE_1 | DMA_CCR_MSIZE_1 | DMA_CCR_PL | tcie;
	ch->CCR |= DMA_CCR_EN;
}

void Capture_Start(uint32_t n, uint32_t latency) {
	n_trig = 0;
	n_strobe = 0;
	n_overcapture = 0;
	n_target = n;
	cap_latency = latency;
	lat_ok = 0;

	Load_Start();
	TIM2->SR = 0; // drop anything captured before the start
	cap_state = CAP_CAPTURING;

	if (cap_path == PATH_DMA) {
		// channel 5 copies the edge time, channel 7 copies the encoder or, for LATENCY, the time of the copy
		dma_start(DMA1_Channel5, &TIM2->CCR1, t_trig, n, 0);
		if (latency)
			dma_start(DMA1_Channel7, &TIM2->CNT, t_x, n, DMA_CCR_TCIE);
		else
			dma_start(DMA1_Channel7, &TIM3->CNT, t_x, n, DMA_CCR_TCIE);
		dma_start(DMA1_Channel1, &TIM2->CCR3, t_strobe, CAPTURE_MAX, 0);
		TIM2->DIER |= TIM_DIER_CC1DE | TIM_DIER_CC2DE | TIM_DIER_CC3DE;
	} else {
		TIM2->DIER |= TIM_DIER_CC1IE | TIM_DIER_CC3IE;
	}
}

// ISR path: CNT first, then the encoder, then CCR1
void TIM2_IRQHandler(void) {
	uint32_t cnt, enc, t, sr;

	cnt = TIM2->CNT;
	enc = TIM3->CNT;
	GPIOA->ODR ^= (1<<DEBUG_PIN);
	sr = TIM2->SR;

	if ((sr & TIM_SR_CC1IF) != 0) {
		t = TIM2->CCR1; // reading CCR1 clears CC1IF
		// the edge came after CNT was read (we came in for a strobe), so read it again
		if ((int32_t)(cnt - t) < 0)
			cnt = TIM2->CNT;
		t_trig[n_trig] = t;
		if (cap_latency)
			t_x[n_trig] = cnt;
		else
			t_x[n_trig] = enc;
		n_trig++;
	}

	if ((sr & TIM_SR_CC3IF) != 0) {
		if (n_strobe < CAPTURE_MAX) {
			t_strobe[n_strobe] = TIM2->CCR3;
			n_strobe++;
		} else {
			(void)TIM2->CCR3;
		}
	}

	// a second edge came before we read the first one
	// plain write, a read-modify-write here could clear a new CC1IF
	if ((sr & (TIM_SR_CC1OF | TIM_SR_CC3OF)) != 0) {
		n_overcapture++;
		TIM2->SR = ~(TIM_SR_CC1OF | TIM_SR_CC3OF);
	}

	if (n_trig >= n_target) {
		TIM2->DIER &= ~(TIM_DIER_CC1IE | TIM_DIER_CC3IE);
		Load_Stop();
		cap_state = CAP_DONE;
	}
}

// DMA path: channel 7 is the last copy of the last event
void DMA1_Channel7_IRQHandler(void) {
	uint32_t sr;

	DMA1->IFCR = DMA_IFCR_CGIF7;

	TIM2->DIER &= ~(TIM_DIER_CC1DE | TIM_DIER_CC2DE | TIM_DIER_CC3DE);
	DMA1_Channel1->CCR &= ~DMA_CCR_EN;
	DMA1_Channel5->CCR &= ~DMA_CCR_EN;
	DMA1_Channel7->CCR &= ~DMA_CCR_EN;

	n_trig = n_target - DMA1_Channel5->CNDTR;
	n_strobe = CAPTURE_MAX - DMA1_Channel1->CNDTR;

	// no interrupt to count them one by one, so this is at most 1 per channel
	// CC2OF is always set, nothing reads CCR2
	sr = TIM2->SR;
	if (sr & TIM_SR_CC1OF)
		n_overcapture++;
	if (sr & TIM_SR_CC3OF)
		n_overcapture++;
	TIM2->SR = ~(TIM_SR_CC1OF | TIM_SR_CC2OF | TIM_SR_CC3OF);

	Load_Stop();
	cap_state = CAP_DONE;
}

static int cmp_u32(const void *a, const void *b) {
	uint32_t x = *(const uint32_t *)a;
	uint32_t y = *(const uint32_t *)b;
	return (x > y) - (x < y);
}

// median and max for the OLED, sorts t_x so only after the dump
static void latency_stats(void) {
	uint32_t i;

	if (n_trig == 0)
		return;
	for (i=0; i<n_trig; i++)
		t_x[i] = t_x[i] - t_trig[i];
	qsort((void *)t_x, n_trig, sizeof(uint32_t), cmp_u32);
	lat_med = t_x[n_trig/2];
	lat_max = t_x[n_trig-1];
	lat_ok = 1;
}

// E,<k>,<t_trig>,<enc>,-   CAPTURE
// E,<k>,<t_trig>,-,<lat>   LATENCY, lat in ticks
// S,<k>,<t_strobe>
// END,<n_trig>,<n_strobe>,<n_overcapture>
void Capture_Dump(void) {
	uint32_t i;

	Load_Wait();

	for (i=0; i<n_trig; i++) {
		if (cap_latency)
			printf("E,%u,%u,-,%u\n", i, t_trig[i], t_x[i] - t_trig[i]);
		else
			printf("E,%u,%u,%u,-\n", i, t_trig[i], t_x[i] & 0xFFFF);
	}

	for (i=0; i<n_strobe; i++)
		printf("S,%u,%u\n", i, t_strobe[i]);

	printf("END,%u,%u,%u\n", n_trig, n_strobe, n_overcapture);

	if (cap_latency)
		latency_stats();

	cap_state = CAP_IDLE;
}
