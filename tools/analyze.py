#  Shaliah Fricas
#  ENGIN 346 Final Project, Team 2 (P2): dump analysis tool
#
#  Reads one or more raw dumps saved by capture.py and prints the numbers the
#  tests ask for. Several files = several blocks of the same cell, pooled.
#
#  python tools/analyze.py periods  data/raw/*_t1_hw_L0_b*.txt --hz 1000 --hist t1_hw_L0.png
#  python tools/analyze.py latency  data/raw/*_t2_dma_L3_b*.txt
#  python tools/analyze.py strobe   data/raw/*_t3_L0_b*.txt
#  python tools/analyze.py accel    data/raw/*_t6*.txt --clock-ppm 12.5
#  python tools/analyze.py clock    --measured 1000.0123 --nominal 1000
#
#  All times in the dump are raw TIM2 ticks of 12.5 ns. Every difference uses
#  unsigned 32-bit subtraction, (b - a) mod 2^32, so the wrap every 53.7 s is harmless.
#
#  Needs numpy, and matplotlib only for --hist.

import argparse
import glob
import sys

import numpy as np

TICK_NS = 12.5
WRAP = 2 ** 32
LIMIT_NS = 10_000.0  # pass criterion: pairing latency <= 10 us at the 99.9th percentile


def udiff(a, b):
    # b - a as unsigned 32-bit, works on numbers or numpy arrays
    return (np.asarray(b, dtype=np.int64) - np.asarray(a, dtype=np.int64)) % WRAP


def load(path):
    # one dump file -> dict of numpy arrays plus the header and END counts
    d = {"path": path, "header": {}, "E_t": [], "E_enc": [], "E_lat": [], "S_t": [], "I_t": [], "I_a": [],
         "end": None}
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                key, _, val = line[1:].partition(":")
                d["header"][key.strip()] = val.strip()
                continue
            p = line.split(",")
            if p[0] == "E":
                d["E_t"].append(int(p[2]))
                d["E_enc"].append(None if p[3] == "-" else int(p[3]))
                d["E_lat"].append(None if p[4] == "-" else int(p[4]))
            elif p[0] == "S":
                d["S_t"].append(int(p[2]))
            elif p[0] == "I":
                d["I_t"].append(int(p[2]))
                d["I_a"].append(float(p[3]))
            elif p[0] == "END":
                d["end"] = tuple(int(x) for x in p[1:4])
    if d["end"] is None:
        print(f"warning: {path} has no END line, the dump may be cut off", file=sys.stderr)
    elif d["end"][2] != 0:
        print(f"warning: {path} reports {d['end'][2]} overcaptures", file=sys.stderr)
    return d


def stats(ns, label):
    # summary line for a set of values in ns
    x = np.asarray(ns, dtype=float)
    if x.size == 0:
        print(f"{label}: no values")
        return {}
    s = {
        "n": x.size,
        "mean": x.mean(),
        "std": x.std(ddof=1) if x.size > 1 else 0.0,
        "min": x.min(),
        "median": np.percentile(x, 50),
        "p99": np.percentile(x, 99),
        "p99.9": np.percentile(x, 99.9),
        "max": x.max(),
    }
    s["p-p"] = s["max"] - s["min"]
    print(f"{label}  (n = {s['n']}, values in ns)")
    for k in ("mean", "std", "min", "median", "p99", "p99.9", "max", "p-p"):
        print(f"  {k:>7}: {s[k]:12.2f}")
    return s


def histogram(ns, title, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = np.asarray(ns, dtype=float)
    # values sit on 12.5 ns steps, so put one bin per tick when the spread allows it
    lo, hi = x.min(), x.max()
    steps = int(round((hi - lo) / TICK_NS)) + 1
    bins = np.arange(lo - TICK_NS / 2, hi + TICK_NS, TICK_NS) if steps <= 400 else 100
    plt.figure(figsize=(6, 3.5))
    plt.hist(x, bins=bins)
    plt.xlabel("ns")
    plt.ylabel("count")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    print(f"histogram saved to {out}")


def cmd_periods(args):
    # Test 1: periods are differences between consecutive t_trig values, per block
    periods = []
    for path in args.files:
        d = load(path)
        periods.extend(udiff(d["E_t"][:-1], d["E_t"][1:]) * TICK_NS)
    s = stats(periods, "trigger period")
    if args.hz and s:
        nominal = 1e9 / args.hz
        print(f"  nominal: {nominal:12.2f}  (mean is {(s['mean'] - nominal) / nominal * 1e6:+.3f} ppm off)")
    if args.hist and s:
        histogram(periods, "trigger period", args.hist)


def cmd_latency(args):
    # Test 2: <lat> column is already in ticks (LATENCY on DMA, or CNT - CCR1 in the ISR)
    lat = []
    for path in args.files:
        d = load(path)
        vals = [v for v in d["E_lat"] if v is not None]
        if not vals:
            print(f"warning: {path} has no latency values (was it a CAPTURE run?)", file=sys.stderr)
        lat.extend(np.array(vals, dtype=float) * TICK_NS)
    s = stats(lat, "pairing latency")
    if s:
        verdict = "PASS" if s["p99.9"] <= LIMIT_NS else "FAIL"
        print(f"  99.9th percentile {s['p99.9']:.2f} ns vs {LIMIT_NS:.0f} ns limit: {verdict}")
    if args.hist and s:
        histogram(lat, "pairing latency", args.hist)


def cmd_strobe(args):
    # Test 3: delay from each strobe back to the trigger before it
    delays = []
    for path in args.files:
        d = load(path)
        t = np.array(d["E_t"], dtype=np.int64)
        s_ = np.array(d["S_t"], dtype=np.int64)
        if t.size == 0 or s_.size == 0:
            continue
        # put both streams on one line measured from the first trigger (fine for captures under 53.7 s)
        rt = udiff(t[0], t)
        rs = udiff(t[0], s_)
        idx = np.searchsorted(rt, rs, side="right") - 1
        ok = idx >= 0  # drop strobes that came before the first trigger
        delays.extend((rs[ok] - rt[idx[ok]]) * TICK_NS)
    s = stats(delays, "strobe delay")
    if s:
        print(f"  mean {s['mean'] / 1000:.4f} us is the constant the lab can subtract; "
              f"std {s['std']:.2f} ns is what it cannot")
    if args.hist and s:
        histogram(delays, "strobe delay", args.hist)


def cmd_accel(args):
    # Test 6: accelerometer data-ready period, offset from 1 ms in ppm after the Test 0 correction
    periods = []
    for path in args.files:
        d = load(path)
        periods.extend(udiff(d["I_t"][:-1], d["I_t"][1:]) * TICK_NS)
    if not periods:
        sys.exit("no I lines found")
    # if the board clock runs fast by e ppm, every tick is shorter, so true time = ticks * 12.5 ns / (1 + e)
    corr = 1.0 / (1.0 + args.clock_ppm * 1e-6)
    periods = np.asarray(periods) * corr
    s = stats(periods, f"accel period (corrected by {args.clock_ppm:+.3f} ppm)")
    nominal = 1e9 / args.odr
    print(f"  offset from {nominal:.0f} ns: {(s['mean'] - nominal) / nominal * 1e6:+.3f} ppm")


def cmd_clock(args):
    # Test 0: the board cannot see its own clock error, so it comes from an outside frequency measurement
    ppm = (args.measured - args.nominal) / args.nominal * 1e6
    tick = TICK_NS / (1 + ppm * 1e-6)
    print(f"clock error = ({args.measured} - {args.nominal}) / {args.nominal} x 10^6 = {ppm:+.3f} ppm")
    print(f"true tick   = 12.5 ns / (1 + ({ppm:+.3f} x 10^-6)) = {tick:.6f} ns")


def main():
    ap = argparse.ArgumentParser(description="Analyze P2 raw dumps")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("periods", help="Test 1 trigger period jitter")
    p.add_argument("files", nargs="+")
    p.add_argument("--hz", type=float, help="nominal trigger rate, to report the mean offset")
    p.add_argument("--hist", help="save a histogram PNG here")
    p.set_defaults(fn=cmd_periods)

    p = sub.add_parser("latency", help="Test 2 pairing latency")
    p.add_argument("files", nargs="+")
    p.add_argument("--hist")
    p.set_defaults(fn=cmd_latency)

    p = sub.add_parser("strobe", help="Test 3 strobe delay")
    p.add_argument("files", nargs="+")
    p.add_argument("--hist")
    p.set_defaults(fn=cmd_strobe)

    p = sub.add_parser("accel", help="Test 6 accelerometer clock")
    p.add_argument("files", nargs="+")
    p.add_argument("--clock-ppm", type=float, default=0.0, help="board clock error from Test 0")
    p.add_argument("--odr", type=float, default=1000.0, help="output data rate in Hz (default 1000)")
    p.set_defaults(fn=cmd_accel)

    p = sub.add_parser("clock", help="Test 0 clock error from a measured trigger frequency")
    p.add_argument("--measured", type=float, required=True, help="frequency measured on PA8, Hz")
    p.add_argument("--nominal", type=float, default=1000.0)
    p.set_defaults(fn=cmd_clock)

    args = ap.parse_args()
    # Windows shells pass "data/raw/*.txt" through as text, so expand it here
    if hasattr(args, "files"):
        found = []
        for pattern in args.files:
            matches = sorted(glob.glob(pattern))
            if not matches:
                sys.exit(f"no files match {pattern}")
            found.extend(matches)
        args.files = found
        print(f"{len(found)} file(s): " + ", ".join(found))
    args.fn(args)


if __name__ == "__main__":
    main()
