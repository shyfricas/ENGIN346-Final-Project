#  ENGIN 346 Final Project, Team 2 (P2): builds data/runs.csv from the dump headers
#
#  One row per file in data/raw. Every value comes from the file itself: the
#  header capture.py wrote (date, commands, STAT? reply, firmware commit) and
#  the END line. Nothing in data/raw is changed.
#
#  python analysis/make_runs_csv.py

import csv
import glob
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(REPO, "data", "raw")
OUT = os.path.join(REPO, "data", "runs.csv")

COLS = ["file", "date", "test", "trigger", "rate_hz", "path", "load", "run", "events", "strobes",
        "overcaptures", "generator", "commit", "note"]


def read(path):
    head, end, n_e, n_s, n_i, n_p = {}, None, 0, 0, 0, 0
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("# ") and ":" in line:
            k, v = line[2:].split(":", 1)
            head[k.strip()] = v.strip()
        elif line.startswith("END,"):
            end = line.strip().split(",")[1:]
        elif line.startswith("E,"):
            n_e += 1
        elif line.startswith("S,"):
            n_s += 1
        elif line.startswith("I,"):
            n_i += 1
        elif line.startswith("P,") or line.startswith("OK POS,"):
            n_p += 1
    return head, end, n_e, n_s, n_i, n_p


rows = []
for path in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
    head, end, n_e, n_s, n_i, n_p = read(path)
    label = head.get("label", "")
    stat = head.get("stat", "").replace("OK STAT,", "").split(",")
    trig, rate, path_, load = (stat + [""] * 7)[0], (stat + [""] * 7)[1], (stat + [""] * 7)[4], (stat + [""] * 7)[5]
    setup = head.get("setup", "")
    if "STORM" in setup:
        load = "STORM " + setup.split("STORM")[1].split("|")[0].strip()
    events = n_e or n_i or n_p
    strobes = end[1] if end else ""
    over = end[2] if end else ""
    if strobes not in ("", "0"):
        gen = "AD2 pattern generator, 10 us pulse 50 us after PA8, into PB10"
    elif label.startswith(("w1_rates", "t0")):
        gen = "AD2 frequency measurement on PA8"
    elif label.startswith("t6"):
        gen = "ICM-42688-P INT1 into PB11"
    elif label.startswith("t7"):
        gen = "P1 board on USART3"
    else:
        gen = "none (strobe unplugged)" if end else ""
    rows.append({
        "file": os.path.basename(path), "date": head.get("date", ""), "test": label.split("_")[0],
        "trigger": trig, "rate_hz": rate, "path": path_, "load": load, "run": head.get("run", ""),
        "events": events if events else "", "strobes": strobes, "overcaptures": over, "generator": gen,
        "commit": head.get("firmware_commit", ""), "note": head.get("note", ""),
    })

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} runs written to {os.path.relpath(OUT, REPO)}")
