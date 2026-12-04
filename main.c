#include "stm32l476xx.h"
#include "SysClock.h"
#include "UART.h"
#include "trigger.h"
#include "capture.h"
#include "encoder.h"
#include "load.h"
#include "accel.h"
#include "link.h"
#include "OLED.h"
#include "cmd.h"

/*
	ENGIN 346 Final Project, Team 2: radar trigger and timestamping unit
	Week 1: hardware trigger on PA.8, trigger and strobe timestamps on TIM2
	Week 2: software trigger on PA.9, load conditions, OLED status
	Week 3: encoder latch by DMA or ISR, latency, accelerometer, link to P1

	Tera Term: STLink Virtual Com Port, 460800 baud, Setup > Terminal > New-line Receive = AUTO
	Jumper PA.8 (D7) to PA.0 (A0), or PA.9 (D8) to PA.0 for the software trigger.
	AD2 strobe (0 to 3.3 V) to PB.10 (D6). Debug pin PA.10 (D2).
	OLED: SCL PB.8 (D15), SDA PB.9 (D14), 3.3 V.
	Encoder A PA.6 (D12), B PA.7 (D11), teed from the P1 rig.
	Accelerometer (3.3 V): SCK PB.13, MISO PB.14, MOSI PB.15, CS PB.12, INT1 PB.11.
	P1 link: PC.4 TX to P1's PC.5, PC.5 RX from P1's PC.4, 115200 baud.

	TRIG 1000        hardware trigger at 1 kHz
	TRIGSW 1000      software trigger at 1 kHz
	TRIGOFF          stop either trigger
	ZERO             encoder count to 0, carriage at home
	PATH DMA         latching path for the next captures: DMA or ISR
	LOAD STORM 20    load for the next captures: IDLE, UART, OLED or STORM <us>
	CAPTURE 100      record 100 triggers with their encoder count, then dump
	LATENCY 100      same, but record the latency instead of the count
	ACCEL 4096       record 4096 accelerometer samples, then dump
	WHOAMI?          accelerometer WHO_AM_I, 0x47
	POS?             ask P1 for its position
	LINK 1000        POS? 1000 times at 20 Hz
	STAT?            trigger, PSC, ARR, path, load, capture state, encoder
*/
int main(void){

	System_Clock_Init(); // Switch System Clock = 80 MHz
	UART2_Init();
	Capture_Init();      // TIM2 first, the I2C and SPI waits use it
	Encoder_Init();
	Trigger_Init();
	Load_Init();
	Accel_Init();
	Link_Init();
	OLED_Init();
	Status_Show("IDLE");

	while(1){
		if (line_ready)
			Cmd_Handle();

		// L4: the display keeps redrawing during the capture
		if (cap_state == CAP_CAPTURING && load_mode == LOAD_OLED)
			Status_Show("CAPTURING");

		if (cap_state == CAP_DONE) {
			Status_Show("DUMPING");
			Capture_Dump();
			Status_Show("IDLE");
		}
	}
}
