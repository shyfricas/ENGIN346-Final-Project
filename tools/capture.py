#  Shaliah Fricas
#  ENGIN 346 Final Project, Team 2 (P2): host capture tool
#
#  Sends commands to the board over the ST-Link COM port, waits for the dump,
#  and saves it to data/raw/ with the run conditions written at the top of the
#  file. The handout says a result without its conditions earns no marks, so
#  every run goes through this script (or run_tests.py, which uses it).
#
#  Example (Test 1, hardware trigger, idle load):
#    python tools/capture.py --port COM5 --label t1_hw_L0_b1 \
#        --setup "TRIG 1000" "LOAD IDLE" --run "CAPTURE 4096" \
#        --note "AD2 strobe 50 us after trigger"
#
#  Needs pyserial:  pip install pyserial

import argparse
import datetime
import os
import subprocess
import sys
import time

import serial

BAUD = 460800
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(REPO, "data", "raw")


def git_commit():
    # local HEAD, plus "-dirty" if there are uncommitted changes
    try:
        sha = subprocess.check_output(["git", "-C", REPO, "rev-parse", "--short", "HEAD"],
                                      text=True).strip()
        dirty = subprocess.check_output(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=no"],
                                        text=True).strip()
        return sha + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def read_line(port, timeout_s):
    # one ASCII line from the board, without the line ending; None on timeout
    end = time.time() + timeout_s
    buf = b""
    while time.time() < end:
        c = port.read(1)
        if not c:
            continue
        if c == b"\n":
            return buf.decode("ascii", errors="replace").rstrip("\r")
        buf += c
    return None


def send(port, cmd, timeout_s=2.0):
    # every command gets exactly one reply: OK... or ERR <code> <reason>
    port.write((cmd + "\n").encode("ascii"))
    reply = read_line(port, timeout_s)
    if reply is None:
        sys.exit(f"no reply to '{cmd}' within {timeout_s} s")
    return reply


def open_port(name):
    port = serial.Serial(name, BAUD, timeout=0.05)
    time.sleep(0.2)
    port.reset_input_buffer()
    return port


def run_capture(port, label, setup, run, note="", commit=None, timeout=120.0, port_name=""):
    # setup commands, STAT?, the run command, then everything up to END goes to data/raw/
    # returns (path, END counts)
    os.makedirs(RAW_DIR, exist_ok=True)

    for cmd in setup:
        reply = send(port, cmd)
        print(f"> {cmd}\n< {reply}")
        if not reply.startswith("OK"):
            sys.exit(f"setup command '{cmd}' was refused: {reply}")

    stat = send(port, "STAT?")
    print(f"> STAT?\n< {stat}")

    reply = send(port, run)
    print(f"> {run}\n< {reply}")
    if not reply.startswith("OK"):
        sys.exit(f"run command was refused: {reply}")

    # everything after OK is the dump, ending with END,<n_trig>,<n_strobe>,<n_overcapture>
    t0 = time.time()
    lines = []
    while True:
        line = read_line(port, timeout - (time.time() - t0))
        if line is None:
            sys.exit(f"timed out after {timeout} s with {len(lines)} lines and no END")
        if line:
            lines.append(line)
        if line.startswith("END,"):
            break

    now = datetime.datetime.now()
    name = f"{now:%Y%m%d_%H%M%S}_{label}.txt"
    path = os.path.join(RAW_DIR, name)
    header = [
        f"# date: {now.isoformat(timespec='seconds')}",
        f"# label: {label}",
        f"# port: {port_name} at {BAUD} baud",
        f"# setup: {' | '.join(setup) if setup else '(none)'}",
        f"# run: {run}",
        f"# stat: {stat}",
        f"# firmware_commit: {commit or git_commit()}",
        f"# note: {note}",
    ]
    with open(path, "w", newline="\n") as f:
        f.write("\n".join(header + lines) + "\n")

    end = tuple(int(x) for x in lines[-1].split(",")[1:4])
    print(f"{lines[-1]}\nsaved {len(lines)} lines to {os.path.relpath(path, REPO)}")
    return path, end


def main():
    ap = argparse.ArgumentParser(description="Run one capture on the P2 board and save the raw dump")
    ap.add_argument("--port", required=True, help="COM port, e.g. COM5 or /dev/tty.usbmodem*")
    ap.add_argument("--label", required=True, help="short run name, used in the file name, e.g. t1_hw_L0_b1")
    ap.add_argument("--setup", nargs="*", default=[], help="commands sent before the run, each must reply OK")
    ap.add_argument("--run", required=True,
                    help="the command that dumps: CAPTURE <n>, LATENCY <n>, ACCEL <n> or LINK <n>")
    ap.add_argument("--note", default="", help="generator settings, wiring, anything else worth recording")
    ap.add_argument("--commit", default=None,
                    help="firmware commit that is flashed on the board (default: local git HEAD)")
    ap.add_argument("--timeout", type=float, default=120.0, help="seconds to wait for END (default 120)")
    args = ap.parse_args()

    port = open_port(args.port)
    try:
        run_capture(port, args.label, args.setup, args.run, args.note, args.commit, args.timeout, args.port)
    finally:
        port.close()


if __name__ == "__main__":
    main()
