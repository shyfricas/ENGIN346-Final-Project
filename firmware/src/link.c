#include "link.h"
#include "config.h"
#include "UART.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define REPLY_MAX 48

static char reply[REPLY_MAX];
static uint32_t t_req, t_first, t_end;

// PC.4 = USART3_TX, PC.5 = USART3_RX, AF7, crossed to P1's board, shared ground
void Link_Init(void) {

	RCC->AHB2ENR |= RCC_AHB2ENR_GPIOCEN;

	GPIOC->MODER &= ~(0x3<<(2*4) | 0x3<<(2*5));
	GPIOC->MODER |= (0x2<<(2*4) | 0x2<<(2*5));
	GPIOC->AFR[0] &= ~(0xF<<(4*4) | 0xF<<(4*5));
	GPIOC->AFR[0] |= (0x7<<(4*4) | 0x7<<(4*5)); // AF7 = USART3
	GPIOC->PUPDR &= ~(0x3<<(2*4) | 0x3<<(2*5));
	GPIOC->PUPDR |= (0x1<<(2*5)); // pull-up on RX so an unplugged link stays idle

	RCC->APB1ENR1 |= RCC_APB1ENR1_USART3EN;
	RCC->CCIPR &= ~RCC_CCIPR_USART3SEL;
	RCC->CCIPR |= RCC_CCIPR_USART3SEL_0; // SYSCLK, same as USART2

	USART_Init(USART3, LINK_BAUD);
}

// sends POS? and waits for one line, polled
// t_req = POS? fully sent, t_first = first reply byte, t_end = the '\n'
// returns 0 on timeout
static int pos_request(void) {
	uint32_t i=0;
	char c;

	while (USART3->ISR & USART_ISR_RXNE)
		(void)USART3->RDR;
	USART3->ICR = USART_ICR_ORECF;

	USART_Write(USART3, (uint8_t *)"POS?\n", 5);
	t_req = TIM2->CNT;
	t_first = 0;

	while ((TIM2->CNT - t_req) < LINK_TIMEOUT) {
		if (USART3->ISR & USART_ISR_ORE)
			USART3->ICR = USART_ICR_ORECF;
		if (USART3->ISR & USART_ISR_RXNE) {
			c = USART3->RDR;
			if (i == 0)
				t_first = TIM2->CNT;
			if (c == '\n') {
				t_end = TIM2->CNT;
				reply[i] = 0;
				return 1;
			}
			if (c != '\r' && i < REPLY_MAX-1) {
				reply[i] = c;
				i++;
			}
		}
	}
	reply[i] = 0;
	return 0;
}

// POS,<t_us>,<enc_counts>,<state> -> enc_counts
static int p1_enc(int32_t *enc) {
	char *p;
	if (strncmp(reply, "POS,", 4) != 0)
		return 0;
	p = strchr(reply+4, ',');
	if (p == 0)
		return 0;
	*enc = strtol(p+1, 0, 10);
	return 1;
}

// POS?: OK POS,<t_us>,<p1_enc>,<state>,<p2_enc>,<diff>,<resp_us>
// diff = P1 count - our count, as 16 bits since TIM3 is 16-bit
void Link_Pos(void) {
	uint32_t enc;
	int32_t p1;

	if (!pos_request()) {
		printf("ERR 7 no reply from P1\n");
		return;
	}
	enc = TIM3->CNT & 0xFFFF;
	if (!p1_enc(&p1)) {
		printf("ERR 7 P1 sent %s\n", reply);
		return;
	}
	printf("OK %s,%u,%d,%u\n", reply, enc, (int16_t)(p1 - enc), (t_end - t_req)/80);
}

// LINK <n>: POS? n times at 20 Hz, one line per request as it goes
// P,<k>,<t_req>,<t_first>,<t_end>,<p1_enc>,<p2_enc>   TIM2 ticks, t_end = 0 on a timeout
// END,0,0,<n_timeouts>
void Link_Test(uint32_t n) {
	uint32_t k, start, n_timeout=0, enc;
	int32_t p1;

	start = TIM2->CNT;
	for (k=0; k<n; k++) {
		while ((TIM2->CNT - start) < LINK_PERIOD);
		start += LINK_PERIOD;

		if (!pos_request()) {
			n_timeout++;
			printf("P,%u,%u,0,0,-,-\n", k, t_req);
			continue;
		}
		enc = TIM3->CNT & 0xFFFF;
		if (!p1_enc(&p1))
			printf("P,%u,%u,%u,%u,-,%u\n", k, t_req, t_first, t_end, enc);
		else
			printf("P,%u,%u,%u,%u,%d,%u\n", k, t_req, t_first, t_end, p1, enc);
	}
	printf("END,0,0,%u\n", n_timeout);
}
