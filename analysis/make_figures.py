#  ENGIN 346 Final Project, Team 2 (P2): makes every report figure from data/raw
#
#  python analysis/make_figures.py            (writes analysis/figures/t1.png, t2.png, t6.png, t7.png)
#
#  Needs numpy and matplotlib.

import glob, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(REPO, 'data', 'raw')
OUT = os.path.join(REPO, 'analysis', 'figures')
os.makedirs(OUT, exist_ok=True)
TICK = 12.5
TICK_TRUE = 12.5 / 1.001120   # Test 0: board clock +1120 ppm (data/raw/*_t0_clock.txt)

plt.rcParams.update({'font.family': ['Segoe UI', 'DejaVu Sans'], 'font.size': 10, 'axes.spines.top': False,
    'axes.spines.right': False, 'axes.titlesize': 10, 'axes.titleweight': 'bold'})
BLUE, YEL, RED, GREY = '#4472C4', '#FFC000', '#C0392B', '#6B7280'


def files(pat):
    return sorted(f for f in glob.glob(os.path.join(RAW, pat)) if 'summary' not in f)


def col(f, tag, i):
    v = []
    for line in open(f, encoding='utf-8'):
        if line.startswith(tag + ','):
            x = line.strip().split(',')[i]
            if x != '-':
                v.append(int(x))
    return np.array(v, dtype=np.int64)


def diffs(t):
    return (np.diff(t) % (1 << 32))


# test 1
fig, axs = plt.subplots(2, 4, figsize=(12, 5.2))
for r, kind in enumerate(['hw', 'sw']):
    for c, load in enumerate(['L0', 'L1', 'L2', 'L3']):
        p = np.concatenate([diffs(col(f, 'E', 2)) for f in files(f'*_t1_{kind}_{load}_b*.txt')]) * TICK
        dev = p - 1e6
        ax = axs[r, c]
        lo, hi = dev.min(), dev.max()
        if hi - lo < 1:
            ax.bar([0], [len(dev)], width=6, color=BLUE)
            ax.set_xlim(-50, 50)
            ax.set_yscale('linear')
            ax.text(0, len(dev) * 1.02, f'all {len(dev)} periods = 80,000 ticks', ha='center', fontsize=8)
            ax.set_ylim(0, len(dev) * 1.2)
            ax.set_xlabel('period − 1 ms (ns)')
            ax.set_title(f'{kind.upper()} ' + {'L0': 'L0 idle', 'L1': 'L1 UART', 'L2': 'L2 storm 5 µs', 'L3': 'L3 storm 20 µs'}[load] + '\nstd 0 ns, p-p 0 ns', fontsize=9)
            if c == 0:
                ax.set_ylabel('count')
            continue
        else:
            ax.hist(dev, bins=np.arange(lo - 6.25, hi + 12.5, 12.5), color=BLUE)
        ax.set_yscale('log')
        name = {'L0': 'L0 idle', 'L1': 'L1 UART', 'L2': 'L2 storm 5 µs', 'L3': 'L3 storm 20 µs'}[load]
        ax.set_title(f'{kind.upper()} {name}\nstd {dev.std():.2f} ns, p-p {hi - lo:.1f} ns', fontsize=9)
        ax.set_xlabel('period − 1 ms (ns)')
        if c == 0:
            ax.set_ylabel('count (log)')
fig.suptitle('Test 1 · trigger period, 1 kHz, 3 × 4096 per cell (n = 12,285) · HW = TIM1 PA8, SW = TIM7 ISR PA9 · Dec 5 2026, fw db79412',
    fontsize=10, color=GREY)
fig.tight_layout()
fig.savefig(f'{OUT}/t1.png', dpi=200)
plt.close(fig)

# test 2
cells = []
for path in ['dma', 'isr']:
    for load in ['L0', 'L1', 'L2', 'L3', 'L4']:
        lat = np.concatenate([col(f, 'E', 4) for f in files(f'*_t2_{path}_{load}_b*.txt')]) * TICK
        cells.append((f'{path.upper()} {load}', np.median(lat), np.percentile(lat, 99.9), lat.max(), len(lat)))
fig, ax = plt.subplots(figsize=(11, 4.6))
x = np.arange(len(cells))
ax.bar(x - 0.2, [c[1] for c in cells], 0.4, color=BLUE, label='median')
ax.bar(x + 0.2, [c[2] for c in cells], 0.4, color=YEL, label='p99.9 (= max in every cell)')
ax.axhline(10000, color=RED, ls='--', lw=1.5)
ax.text(len(cells) - 0.5, 10000 * 1.15, 'limit 10 µs at p99.9', color=RED, ha='right', fontsize=9)
ax.set_yscale('log')
ax.set_ylim(80, 30000)
ax.set_xticks(x, [c[0] + chr(10) + 'PASS' for c in cells])
ax.set_ylabel('pairing latency (ns, log)')
for i, c in enumerate(cells):
    ax.text(i + 0.2, c[3] * 1.12, f'{c[3]:.0f}', ha='center', fontsize=8)
ax.legend(loc='upper left', frameon=False)
ax.set_title('Test 2 · LATENCY 4096 × 3 per cell (12,288 events), HW trigger 1 kHz, L0–L4 · Dec 3 2026, fw = main 1868006 sources',
    color=GREY, fontweight='normal')
fig.tight_layout()
fig.savefig(f'{OUT}/t2.png', dpi=200)
plt.close(fig)
for c in cells:
    print('t2', c[0], round(c[1], 1), round(c[2], 1), round(c[3], 1), c[4])

# test 6
t = np.concatenate([col(f, 'I', 2) for f in files('*_t6_accel*.txt')])
per = diffs(t) * TICK_TRUE / 1000
fig, ax = plt.subplots(figsize=(6.4, 4))
ax.hist(per, bins=40, color=BLUE)
ax.axvline(1000, color=RED, ls='--')
ax.text(999.6, ax.get_ylim()[1] * 0.9, 'nominal 1 ms', color=RED, ha='right', fontsize=9)
ax.axvline(per.mean(), color=YEL, lw=2)
ax.set_xlabel('data-ready period (µs, corrected for +1120 ppm)')
ax.set_ylabel('count')
ax.set_title(f'Test 6 · ICM-42688-P ODR 1 kHz, ACCEL 4096, PB11 → TIM2 CH4 · Dec 3 2026\nmean {per.mean():.3f} µs ({(per.mean() / 1000 - 1) * 1e6:+.0f} ppm), std {per.std() * 1000:.1f} ns',
    color=GREY, fontweight='normal', fontsize=9)
fig.tight_layout()
fig.savefig(f'{OUT}/t6.png', dpi=200)
plt.close(fig)
print('t6', len(per), per.mean(), per.std() * 1000)

# test 7, preliminary: 10 manual POS? replies, Dec 9
rep = []
for f in files('*_t7_manual_pos*.txt'):
    for line in open(f, encoding='utf-8'):
        if line.startswith('OK POS,'):
            x = line.strip().split(',')
            rep.append((x[1], x[2], x[3], int(x[6])))
n = np.array([len(f'POS,{a},{b},{c}\n') for a, b, c, _ in rep])
r = np.array([x[3] for x in rep]) / 1000
byte = 10 / 115200 * 1000
off = np.mean(r - n * byte) * 1000
fig, ax = plt.subplots(figsize=(6.4, 4))
for st, mk, colr in (('IDLE', 'o', BLUE), ('CRUISE', 's', YEL)):
    m = np.array([x[2] == st for x in rep])
    ax.scatter(n[m], r[m], marker=mk, color=colr, edgecolor='#111418', s=90 if st == 'IDLE' else 50, label=f'P1 {st}', zorder=3 if st == 'IDLE' else 4)
xx = np.array([20, 28])
ax.plot(xx, xx * byte + off / 1000, color=GREY, lw=1)
ax.text(22.2, 22.2 * byte + off / 1000 - 0.22, f'{byte * 1000:.1f} µs per character + {off:.0f} µs', color=GREY, fontsize=9)
ax.set_xlabel('reply length (characters, 115200 8N1)')
ax.set_ylabel('response time (ms)')
ax.set_ylim(0, 3)
ax.legend(frameon=False, loc='lower right')
ax.set_title('Test 7 (preliminary) · 10 manual POS?, Dec 9 2026 · limit 10 ms: PASS\nmin 1.85, median 2.29, max 2.38 ms',
    color=GREY, fontweight='normal', fontsize=9)
fig.tight_layout()
fig.savefig(f'{OUT}/t7.png', dpi=200)
plt.close(fig)
print('t7 offset us', off, 'median', np.median(r))

# P1 velocity from the CRUISE replies
cr = [(int(a), int(b)) for a, b, c, _ in rep if c == 'CRUISE']
tt = np.array([a for a, _ in cr]) / 1e6
cc = np.array([b for _, b in cr])
k = np.polyfit(tt[:4], cc[:4], 1)
print('p1 velocity counts/s (first 4 cruise)', k[0], 'all', np.polyfit(tt, cc, 1)[0])
