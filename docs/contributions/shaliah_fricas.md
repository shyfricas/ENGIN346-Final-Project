# Shaliah Fricas

Draft from the commit history. Rewrite it in your own words, keep it to one page, and fill in the two sections marked below.

## What I owned

- Host tools: `host/capture.py` (saves every dump with its run conditions), `analysis/analyze.py` (every statistic, PASS/FAIL against 10 us, plots), `host/run_tests.py` (one job per test).
- `docs/interface_spec.md` (P1/P2 link) and `docs/test_plan.md`.
- Tests: PA6/PA7 5 V check, DMA/ISR checkoff with the AD2 as the encoder, Test 5 dry run.
- Presentation slides 19 to 27.

## What I helped with

- Repository owner; reviewed and merged the Week 3 pull request (#3).

## Commits that show my work

- [7c67e5b](https://github.com/shyfricas/ENGIN346-Final-Project/commit/7c67e5b84656d25f434b863abc020d3dbe67e474) Host capture and analysis tools, P1/P2 interface spec draft
- [c456423](https://github.com/shyfricas/ENGIN346-Final-Project/commit/c4564235f871ffff64b2057921c7c0ba330c0b4e) analyze.py: expand file wildcards so it works in Windows terminals
- [806598c](https://github.com/shyfricas/ENGIN346-Final-Project/commit/806598cfff1d6cf4d6eddfeebe753a5ee63a5276) run_tests.py, analysis for Tests 4, 5 and 7, test plan

## A bug I found and fixed

Symptom: On my Windows laptop, running python tools/analyze.py periods data/raw/t1_*.txt in the command prompt failed with "no such file": it was looking for a file literally named t1_*.txt.

Cause: The script assumed the shell would expand * into the list of matching files before Python starts, which is what Mac and Linux terminals (and Git Bash) do. Windows cmd and PowerShell don't, so the script got the pattern as one filename and tried to open it. Most of our team works on Windows, so the script would have failed for everyone running it from cmd.

Fix (commit c456423): After parse_args(), analyze.py runs each file argument through glob.glob(), sorts the matches, and stops with "no files match …" if a pattern finds nothing. It also prints the list of files it used. Now the command works from cmd, PowerShell or any other terminal.

## The part of the system I understand least

The DMA setup for the encoder latch. I understand what it does: one trigger edge on PA0 makes the DMA copy the trigger time, the encoder count and the strobe time with no CPU involved, which is why it stays at 112.5 ns under any load. What I understand less is the register setup behind it: how setting CC2S = 10 maps TIM2 CH2 onto the same input as CH1, and how CSELR picks request 4 for DMA1 channels 5, 7 and 1.
