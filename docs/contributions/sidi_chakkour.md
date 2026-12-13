# Sidi Chakkour



## What I owned

- Implemented the software trigger using TIM7 interrupts to toggle PA9 (`trigger.c`).
- Developed load conditions L1 through L3 using USART2 transmissions and TIM6 interrupt storms to simulate different levels of CPU workload (`load.c`).
- Accelerometer: Implemented communication with the ICM-42688-P accelerometer through SPI2, including the ACCEL and WHOAMI commands (`accel.c`).
- Tests: Test 1 (8 cells) and Test 4.
- Presentation slides 10 to 13.

## What I helped with

- Modifications to UART communication and the capture system to support different load conditions..

## Commits that show my work

- [8703fce](https://github.com/shyfricas/ENGIN346-Final-Project/commit/8703fce60be4325add61f45cc01a6a560751c2d2) Week 2: software trigger and load conditions
- [0d2b123](https://github.com/shyfricas/ENGIN346-Final-Project/commit/0d2b1235cf9279e781ad24f559a5075ef154fa68) Week 3: accelerometer on SPI2, ACCEL and WHOAMI?
- [9b68458](https://github.com/shyfricas/ENGIN346-Final-Project/commit/9b68458bae5e0488d549fee055ffa1c00475f959) Bench results for Test 1 and Test 4 (88 dumps)

## A bug I found and fixed

During Test 4, the DMA results indicated a lost event even though the recorded periods were consistent The likely cause was an additional edge arriving immediately after the capture ended. The testing script interpreted this as a missing event, which underestimated the maximum capture rate of DMA. Identifying this issue helped distinguish false event-loss indications from actual losses observed in the ISR method under heavy CPU loads

## The part of the system I understand least

The part I understand least is how the synchronization between TIM6 and TIM7 affects software-trigger jitter. I understand the individual purpose of each timer, but predicting how their interrupt timing and priorities interact under heavy CPU loads is more challenging.
