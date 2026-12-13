# Shaliah Fricas

## What I owned

- The host tools that every test runs through: `host/capture.py` sends the commands and saves each dump with its run conditions at the top, `analysis/analyze.py` does the statistics and PASS/FAIL against 10 us, and `host/run_tests.py` runs a whole test from one command.
- The P1/P2 interface spec (`docs/interface_spec.md`) and the test plan (`docs/test_plan.md`).
- The PA6/PA7 5 V check: the STM32L476 pin table lists both as FT_la, so the encoder can connect directly as long as they're used as digital inputs.
- The DMA/ISR checkoff, with the AD2 standing in for the encoder: about 399 counts per trigger on both paths against 400 expected, and LATENCY gave 9 ticks (112.5 ns).
- The Test 5 dry run: 4096 of 4096 triggers captured at 100 Hz on the DMA path, and the fit gave 24.94 mm/s against the 25 mm/s the AD2 was set to.
- Presentation slides 19 to 27 and the demo video.

## What I helped with

- I own the repository. I reviewed and merged the Week 3 pull request (#3).

## Commits that show my work

- [7c67e5b](https://github.com/shyfricas/ENGIN346-Final-Project/commit/7c67e5b84656d25f434b863abc020d3dbe67e474) Host capture and analysis tools, P1/P2 interface spec draft
- [c456423](https://github.com/shyfricas/ENGIN346-Final-Project/commit/c4564235f871ffff64b2057921c7c0ba330c0b4e) analyze.py: expand file wildcards so it works in Windows terminals
- [806598c](https://github.com/shyfricas/ENGIN346-Final-Project/commit/806598cfff1d6cf4d6eddfeebe753a5ee63a5276) run_tests.py, analysis for Tests 4, 5 and 7, test plan

## A bug I found and fixed

**Symptom:** On my Windows laptop, running `python tools/analyze.py periods data/raw/t1_*.txt` in the command prompt failed with "no such file". It was looking for a file literally named `t1_*.txt`.

**Cause:** The script assumed the terminal would expand `*` into the list of matching files before Python starts. Mac and Linux terminals do that, but Windows cmd and PowerShell don't, so the script got the pattern as one filename and tried to open it.

**Fix (commit c456423):** After `parse_args()`, the script runs each file argument through `glob.glob()`, sorts the matches, and stops with "no files match ..." if a pattern finds nothing. It also prints the list of files it used. The file was `tools/analyze.py` then and is `analysis/analyze.py` now.

## The part of the system I understand least

The DMA setup for the encoder latch. I understand what it does: one trigger edge on PA0 makes the DMA copy the trigger time, the encoder count and the strobe time with no CPU involved, which is why it stays at 112.5 ns under any load. What I understand less is the register setup behind it: how setting CC2S = 10 maps TIM2 CH2 onto the same input as CH1, and how CSELR picks request 4 for DMA1 channels 5, 7 and 1.
