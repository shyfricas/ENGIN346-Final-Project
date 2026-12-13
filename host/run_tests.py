#  ENGIN 346 Final Project, Team 2 (P2): runs a whole test, every cell and block
#
#  Each job prints the wiring it needs, waits for Enter, runs every capture
#  through capture.py (so every dump keeps its run conditions), then runs
#  analyze.py on what it just saved.
#
#  python host/run_tests.py --port COM5 t2
#  python host/run_tests.py --port COM5 t2 --only dma_L4      (redo one cell)
#
#  Jobs: w1 w2 t0 t1 t2 t3 t4 t5 t6 t7   (see docs/test_plan.md)

import argparse
import datetime
import os
import subprocess
import sys

from capture import RAW_DIR, REPO, git_commit, open_port, run_capture, send

LOADS = {
    "L0": "LOAD IDLE",
    "L1": "LOAD UART",
    "L2": "LOAD STORM 5",
    "L3": "LOAD STORM 20",
    "L4": "LOAD OLED",
}

ANALYZE = os.path.join(REPO, "analysis", "analyze.py")


def wait(msg):
    print()
    print(msg)
    input("Press Enter when ready... ")


def analyze(*args):
    cmd = [sys.executable, ANALYZE] + [str(a) for a in args]
    print("\n$ python analysis/analyze.py " + " ".join(str(a) for a in args[:1]) + " ...")
    subprocess.run(cmd)


def wanted(args, label):
    return not args.only or any(o in label for o in args.only)


def save_note(label, lines):
    # results typed in by hand (AD2 readings), kept next to the dumps
    os.makedirs(RAW_DIR, exist_ok=True)
    now = datetime.datetime.now()
    path = os.path.join(RAW_DIR, f"{now:%Y%m%d_%H%M%S}_{label}.txt")
    with open(path, "w", newline="\n") as f:
        f.write(f"# date: {now.isoformat(timespec='seconds')}\n# label: {label}\n")
        f.write(f"# firmware_commit: {git_commit()}\n")
        f.write("\n".join(lines) + "\n")
    print(f"saved {os.path.relpath(path, REPO)}")


def blocks(args, port, cell, setup, run, note, timeout=120.0):
    files = []
    for b in range(1, args.blocks + 1):
        label = f"{cell}_b{b}"
        print(f"\n--- {label} ---")
        path, end = run_capture(port, label, setup, run, note, timeout=timeout, port_name=args.port)
        files.append(path)
    return files


def job_w1(args, port):
    wait("Week 1: jumper PA8 to PA0, AD2 scope or frequency meter on PA8.")
    lines = []
    for hz in (10, 1000, 10000):
        print(f"> TRIG {hz}\n< {send(port, f'TRIG {hz}')}")
        stat = send(port, "STAT?")
        f = stat.split(",")
        psc, arr = int(f[3]), int(f[4])
        actual = 80e6 / ((psc + 1) * (arr + 1))
        err = (actual - hz) / hz * 1e6
        print(f"{stat}\nPSC {psc} ARR {arr} -> {actual:.4f} Hz, setting error {err:+.3f} ppm")
        meas = input(f"Frequency the AD2 reads on PA8 at {hz} Hz: ").strip()
        lines.append(f"{hz} Hz: PSC {psc} ARR {arr} set {actual:.4f} Hz ({err:+.3f} ppm), AD2 {meas} Hz")
    save_note("w1_rates", lines)

    wait("Strobe: AD2 pulse 50 us after each trigger edge, 0 to 3.3 V, into PB10.")
    files = blocks(args, port, "w1_strobe_1k", ["TRIG 1000", "LOAD IDLE", "PATH ISR"], "CAPTURE 100",
                   "AD2 strobe 50 us after trigger")
    analyze("strobe", *files)


def job_w2(args, port):
    wait("Week 2 count check: AD2 logic analyzer counting edges on PA8 (trigger) and PB10 (strobe).\n"
         "Start the AD2 recording first, it has to cover the whole 4.1 s capture.")
    files = blocks(args, port, "w2_count_1k", ["TRIG 1000", "LOAD IDLE", "PATH ISR"], "CAPTURE 4096",
                   "AD2 strobe 50 us after trigger, AD2 counting edges")
    ad2_t = input("AD2 trigger edge count during the capture: ").strip()
    ad2_s = input("AD2 strobe edge count during the capture: ").strip()
    save_note("w2_count_ad2", [f"AD2 trigger edges {ad2_t}, strobe edges {ad2_s}",
                               "compare with the END line of " + os.path.basename(files[-1])])
    analyze("count", *files)


def job_t0(args, port):
    wait("Test 0: jumper PA8 to PA0, AD2 frequency meter on PA8, gate or average over at least 10 s.")
    print(f"> TRIG 1000\n< {send(port, 'TRIG 1000')}")
    meas = input("Frequency the AD2 reads on PA8 (Hz, all the digits it gives): ").strip()
    save_note("t0_clock", [f"TRIG 1000, AD2 measured {meas} Hz, averaged at least 10 s"])
    analyze("clock", "--measured", meas, "--nominal", "1000")


def job_t1(args, port):
    for trig, cmd, pin in (("hw", "TRIG 1000", "PA8"), ("sw", "TRIGSW 1000", "PA9 (D8)")):
        if not any(wanted(args, f"t1_{trig}_{l}") for l in ("L0", "L1", "L2", "L3")):
            continue
        wait(f"Test 1 {trig.upper()}: jumper {pin} to PA0. AD2 strobe can stay connected.")
        for l in ("L0", "L1", "L2", "L3"):
            cell = f"t1_{trig}_{l}"
            if not wanted(args, cell):
                continue
            files = blocks(args, port, cell, [cmd, LOADS[l], "PATH ISR"], "CAPTURE 4096",
                           f"{trig} trigger at 1 kHz, {l}")
            analyze("periods", *files, "--hz", "1000", "--hist", os.path.join(RAW_DIR, cell + ".png"))
    print("\nAlso check one HW cell and one SW cell against the AD2's own period measurement (std and p-p).")


def job_t2(args, port):
    wait("Test 2: jumper PA8 to PA0, OLED connected (needed for L4).")
    for path in ("dma", "isr"):
        for l in ("L0", "L1", "L2", "L3", "L4"):
            cell = f"t2_{path}_{l}"
            if not wanted(args, cell):
                continue
            files = blocks(args, port, cell, ["TRIG 1000", LOADS[l], f"PATH {path.upper()}"], "LATENCY 4096",
                           f"pairing latency, {path} path, {l}")
            analyze("latency", *files, "--hist", os.path.join(RAW_DIR, cell + ".png"))
    analyze("summary", "t2")


def job_t3(args, port):
    wait("Test 3: AD2 pulse 50 us after each trigger edge into PB10.\n"
         "Also measure the same delay on the AD2 (trigger edge to strobe edge, mean and spread).")
    for l in ("L0", "L3"):
        cell = f"t3_{l}"
        if not wanted(args, cell):
            continue
        files = blocks(args, port, cell, ["TRIG 1000", LOADS[l], "PATH ISR"], "CAPTURE 4096",
                       f"AD2 strobe 50 us after trigger, {l}")
        analyze("strobe", *files, "--hist", os.path.join(RAW_DIR, cell + ".png"))
    meas = input("AD2 delay measurement (mean and spread, e.g. '50.04 us, 8 ns'): ").strip()
    save_note("t3_ad2", [f"AD2 trigger to strobe delay: {meas}"])


def job_t4(args, port):
    wait("Test 4: jumper PA8 to PA0. UNPLUG the strobe from PB10 so only triggers are counted.\n"
         "AD2 logic analyzer on PA8 if you want to check edge counts at the last passing rate.")
    lines = []
    for path in ("dma", "isr"):
        for l in ("L0", "L3"):
            if not wanted(args, f"t4_{path}_{l}"):
                continue
            hz, best = 10000, None
            while hz <= 5120000:
                cell = f"t4_{path}_{l}_{hz}hz"
                ok = True
                for b in range(1, args.blocks + 1):
                    _, end = run_capture(port, f"{cell}_b{b}", [f"TRIG {hz}", LOADS[l], f"PATH {path.upper()}"],
                                         "CAPTURE 4096", f"rate limit, {path}, {l}, strobe unplugged",
                                         port_name=args.port)
                    if end[0] != 4096 or end[2] != 0:
                        ok = False
                        break
                if not ok:
                    break
                best = hz
                hz *= 2
            line = f"{path.upper()} {l}: highest rate with no loss over {args.blocks} blocks = {best} Hz (lost at {hz} Hz)"
            print("\n" + line)
            lines.append(line)
    print(f"> TRIG 1000\n< {send(port, 'TRIG 1000')}")
    save_note("t4_summary", lines)


def job_t5(args, port):
    wait("Test 5 (with P1): encoder A to PA6, B to PA7, ground shared, link PC4/PC5 crossed.\n"
         "P1 homes the carriage. When you press Enter, P2 zeroes and starts a 41 s capture at 100 Hz,\n"
         "so tell P1 to start the 25 mm/s move right after.")
    files = blocks(args, port, "t5_dma_100hz", ["ZERO", "TRIG 100", "LOAD IDLE", "PATH DMA"], "CAPTURE 4096",
                   "P1 move cruising at 25 mm/s", timeout=150)
    wait("Wait until the carriage has stopped.")
    reply = send(port, "POS?")
    print(f"> POS?\n< {reply}")
    save_note("t5_pos", ["POS? after the move: " + reply,
                         "fields: OK POS,<p1 t_us>,<p1 enc>,<p1 state>,<p2 enc>,<p1 - p2>,<response us>"])
    analyze("velocity", *files)


def job_t6(args, port):
    wait("Test 6: accelerometer on 3.3 V, SPI2 on PB13/14/15, CS PB12, INT1 to PB11.")
    reply = send(port, "WHOAMI?")
    print(f"> WHOAMI?\n< {reply}")
    files = blocks(args, port, "t6_accel", [], "ACCEL 4096", "ICM-42688-P, ODR 1 kHz")
    ppm = input("Test 0 clock error in ppm (blank = 0): ").strip() or "0"
    analyze("accel", *files, "--clock-ppm", ppm)


def job_t7(args, port):
    wait("Test 7 (with P1): link PC4/PC5 crossed, ground shared.\n"
         "P1 runs 50 mm/s moves back and forth for the whole 50 s while P2 sends POS? at 20 Hz.")
    files = blocks(args, port, "t7_link", [], "LINK 1000", "P1 moving at 50 mm/s", timeout=150)
    analyze("link", *files)


JOBS = {"w1": job_w1, "w2": job_w2, "t0": job_t0, "t1": job_t1, "t2": job_t2, "t3": job_t3,
        "t4": job_t4, "t5": job_t5, "t6": job_t6, "t7": job_t7}


def main():
    ap = argparse.ArgumentParser(description="Run every cell of one P2 test")
    ap.add_argument("job", choices=sorted(JOBS))
    ap.add_argument("--port", required=True, help="COM port, e.g. COM5 or /dev/tty.usbmodem*")
    ap.add_argument("--blocks", type=int, default=None, help="blocks per cell (default 3, 1 for w1, w2, t5, t6, t7)")
    ap.add_argument("--only", nargs="*", help="only cells whose label contains one of these, e.g. dma_L4")
    args = ap.parse_args()
    if args.blocks is None:
        args.blocks = 1 if args.job in ("w1", "w2", "t5", "t6", "t7") else 3

    port = open_port(args.port)
    try:
        JOBS[args.job](args, port)
    finally:
        port.close()


if __name__ == "__main__":
    main()
