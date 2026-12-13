#  Shaliah Fricas
#  ENGIN 346 Final Project, Team 2 (P2): dump analysis tool
#
#  Reads one or more raw dumps saved by capture.py and prints the numbers the
#  tests ask for. Several files = several blocks of the same cell, pooled.
#
#  python analysis/analyze.py periods  data/raw/*_t1_hw_L0_b*.txt --hz 1000 --hist t1_hw_L0.png
#  python analysis/analyze.py latency  data/raw/*_t2_dma_L3_b*.txt
#  python analysis/analyze.py strobe   data/raw/*_t3_L0_b*.txt
#  python analysis/analyze.py accel    data/raw/*_t6*.txt --clock-ppm 12.5
#  python analysis/analyze.py clock    --measured 1000.0123 --nominal 1000
#  python analysis/analyze.py count    data/raw/*_t4_*.txt
#  python analysis/analyze.py velocity data/raw/*_t5_*.txt --counts-per-mm 100
#  python analysis/analyze.py link     data/raw/*_t7_*.txt
#  python analysis/analyze.py summary  t2        (one table row per cell, for the report)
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
         "P": [], "end": None}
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
            elif p[0] == "P":
                # P,<k>,<t_req>,<t_first>,<t_end>,<p1_enc>,<p2_enc>, t_end = 0 on a timeout
                d["P"].append((int(p[2]), int(p[3]), int(p[4])))
            elif p[0] == "END":
                d["end"] = tuple(int(x) for x in p[1:4])
    if d["end"] is None:
        print(f"warning: {path} has no END line, the dump may be cut off", file=sys.stderr)
    elif d["end"][2] != 0:
        print(f"warning: {path} reports {d['end'][2]} overcaptures", file=sys.stderr)
    return d


def periods_ns(d):
    return list(udiff(d["E_t"][:-1], d["E_t"][1:]) * TICK_NS)


def latency_ns(d):
    return [v * TICK_NS for v in d["E_lat"] if v is not None]


def strobe_delays(d):
    # delay from each strobe back to the trigger before it, in ns
    t = np.array(d["E_t"], dtype=np.int64)
    s_ = np.array(d["S_t"], dtype=np.int64)
    if t.size == 0 or s_.size == 0:
        return []
    # put both streams on one line measured from the first trigger (fine for captures under 53.7 s)
    rt = udiff(t[0], t)
    rs = udiff(t[0], s_)
    idx = np.searchsorted(rt, rs, side="right") - 1
    ok = idx >= 0  # drop strobes that came before the first trigger
    return list((rs[ok] - rt[idx[ok]]) * TICK_NS)


def stats(ns, label, show=True):
    # summary line for a set of values in ns
    x = np.asarray(ns, dtype=float)
    if x.size == 0:
        if show:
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
    if not show:
        return s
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
        delays.extend(strobe_delays(load(path)))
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


def cmd_count(args):
    # week 2 count check and Test 4: records against what was asked for, and overcaptures
    for path in args.files:
        d = load(path)
        run = d["header"].get("run", "?")
        asked = run.split()[-1] if run != "?" else "?"
        end = d["end"] or ("?", "?", "?")
        lost = "LOSS" if (end[2] != 0 or str(end[0]) != asked) else "ok"
        print(f"{path}: asked {asked}, E lines {len(d['E_t'])}, S lines {len(d['S_t'])}, "
              f"END {end[0]},{end[1]},{end[2]} -> {lost}")


def cmd_velocity(args):
    # Test 5: fit encoder count against trigger time over the cruise phase, the slope is the velocity
    for path in args.files:
        d = load(path)
        enc = np.array([e for e in d["E_enc"] if e is not None], dtype=float)
        if enc.size < 10:
            print(f"{path}: not enough encoder values (was it a LATENCY run?)")
            continue
        t = udiff(d["E_t"][0], d["E_t"][:enc.size]) * TICK_NS * 1e-9
        enc = np.unwrap(enc, period=65536)  # TIM3 is 16-bit

        if args.start is not None:
            cruise = (t >= args.start) & (t <= args.stop)
        else:
            # cruise = the longest run where the smoothed speed is within 3 % of the typical moving speed
            v = np.gradient(enc, t)
            k = max(1, int(round(0.2 / np.median(np.diff(t)))))
            vs = np.convolve(v, np.ones(k) / k, mode="same")
            moving = np.abs(vs) > 0.5 * np.abs(vs).max()
            v_typ = np.median(vs[moving])
            near = np.abs(vs - v_typ) < 0.03 * abs(v_typ)
            best, cur, best_end = 0, 0, 0
            for i, ok in enumerate(near):
                cur = cur + 1 if ok else 0
                if cur > best:
                    best, best_end = cur, i
            cruise = np.zeros(t.size, dtype=bool)
            cruise[best_end - best + 1: best_end + 1] = True

        slope, icept = np.polyfit(t[cruise], enc[cruise], 1)
        resid = enc[cruise] - (slope * t[cruise] + icept)
        print(f"{path}")
        print(f"  cruise from {t[cruise][0]:.2f} s to {t[cruise][-1]:.2f} s, {cruise.sum()} points")
        print(f"  velocity {slope:.2f} counts/s = {slope / args.counts_per_mm:.3f} mm/s "
              f"(at {args.counts_per_mm} counts/mm), fit residual std {resid.std():.2f} counts")
        print(f"  last count in the capture: {int(enc[-1]) % 65536}  (compare with POS? after the move)")


def cmd_link(args):
    # Test 7: POS? response times; to the first byte back, and to the end of the reply line
    first, full, timeouts = [], [], 0
    for path in args.files:
        d = load(path)
        for t_req, t_first, t_end in d["P"]:
            if t_end == 0:
                timeouts += 1
                continue
            first.append(udiff(t_req, t_first) * TICK_NS / 1e6)
            full.append(udiff(t_req, t_end) * TICK_NS / 1e6)
    for name, x in (("first byte back", first), ("whole reply", full)):
        x = np.asarray(x)
        if x.size == 0:
            print(f"{name}: no replies")
            continue
        print(f"{name}  (n = {x.size}, ms)")
        for k, v in (("mean", x.mean()), ("median", np.median(x)), ("p99", np.percentile(x, 99)),
                     ("max", x.max())):
            print(f"  {k:>7}: {v:8.3f}")
    print(f"  timeouts: {timeouts}")
    if full:
        verdict = "PASS" if max(full) <= 10.0 and timeouts == 0 else "FAIL"
        print(f"  max whole reply {max(full):.3f} ms vs P1's 10 ms: {verdict}")


def cmd_summary(args):
    # one row per cell for t1, t2 or t3, ready to paste into the report
    import os
    raw = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
    cells = {}
    for path in sorted(glob.glob(os.path.join(raw, f"*_{args.test}_*_b*.txt"))):
        d = load(path)
        label = d["header"].get("label", os.path.basename(path))
        cells.setdefault(label.rsplit("_b", 1)[0], []).append(d)
    if not cells:
        sys.exit(f"no {args.test} dumps in {raw}")

    if args.test == "t2":
        print("| Cell | n | Median (ns) | p99 (ns) | p99.9 (ns) | Max (ns) | Result |")
        print("| --- | --- | --- | --- | --- | --- | --- |")
        for cell, ds in cells.items():
            s = stats(sum((latency_ns(d) for d in ds), []), cell, show=False)
            if s:
                res = "PASS" if s["p99.9"] <= LIMIT_NS else "FAIL"
                print(f"| {cell} | {s['n']} | {s['median']:.1f} | {s['p99']:.1f} | {s['p99.9']:.1f} | "
                      f"{s['max']:.1f} | {res} |")
    elif args.test == "t1":
        print("| Cell | n | Mean (ns) | Std (ns) | Peak-to-peak (ns) |")
        print("| --- | --- | --- | --- | --- |")
        for cell, ds in cells.items():
            s = stats(sum((periods_ns(d) for d in ds), []), cell, show=False)
            if s:
                print(f"| {cell} | {s['n']} | {s['mean']:.2f} | {s['std']:.2f} | {s['p-p']:.1f} |")
    elif args.test == "t3":
        print("| Cell | n | Mean (us) | Std (ns) | Peak-to-peak (ns) |")
        print("| --- | --- | --- | --- | --- |")
        for cell, ds in cells.items():
            s = stats(sum((strobe_delays(d) for d in ds), []), cell, show=False)
            if s:
                print(f"| {cell} | {s['n']} | {s['mean'] / 1000:.4f} | {s['std']:.2f} | {s['p-p']:.1f} |")
    else:
        sys.exit("summary works for t1, t2 and t3")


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

    p = sub.add_parser("count", help="Week 2 count check and Test 4 rate limit: records and overcaptures")
    p.add_argument("files", nargs="+")
    p.set_defaults(fn=cmd_count)

    p = sub.add_parser("velocity", help="Test 5 velocity from encoder count against trigger time")
    p.add_argument("files", nargs="+")
    p.add_argument("--counts-per-mm", type=float, default=100.0, help="encoder counts per mm (default 100)")
    p.add_argument("--start", type=float, help="cruise start in s from the first trigger (default: found)")
    p.add_argument("--stop", type=float, help="cruise end in s")
    p.set_defaults(fn=cmd_velocity)

    p = sub.add_parser("link", help="Test 7 POS? response times")
    p.add_argument("files", nargs="+")
    p.set_defaults(fn=cmd_link)

    p = sub.add_parser("summary", help="table of every cell of t1, t2 or t3 in data/raw")
    p.add_argument("test", choices=["t1", "t2", "t3"])
    p.set_defaults(fn=cmd_summary)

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
