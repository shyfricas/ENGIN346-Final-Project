# Sidi Chakkour

Draft from the commit history. Rewrite it in your own words, keep it to one page, and fill in the two sections marked below.

## What I owned

- Software trigger: TIM7 interrupt toggling PA9 (`trigger.c`).
- Load conditions L1 to L3: USART2 dummy TX, TIM6 storm timed against TIM2->CNT (`load.c`).
- Accelerometer: ICM-42688-P on SPI2, data ready on TIM2 CH4, ACCEL and WHOAMI? (`accel.c`).
- Tests: Test 1 (8 cells) and Test 4.
- Presentation slides 10 to 13.

## What I helped with

- UART and capture changes for the load conditions.

## Commits that show my work

- [8703fce](https://github.com/shyfricas/ENGIN346-Final-Project/commit/8703fce60be4325add61f45cc01a6a560751c2d2) Week 2: software trigger and load conditions
- [0d2b123](https://github.com/shyfricas/ENGIN346-Final-Project/commit/0d2b1235cf9279e781ad24f559a5075ef154fa68) Week 3: accelerometer on SPI2, ACCEL and WHOAMI?
- [9b68458](https://github.com/shyfricas/ENGIN346-Final-Project/commit/9b68458bae5e0488d549fee055ffa1c00475f959) Bench results for Test 1 and Test 4 (88 dumps)

## A bug I found and fixed

_(Fill in: the symptom, how you found the cause, and the fix.)_

## The part of the system I understand least

_(Fill in.)_
