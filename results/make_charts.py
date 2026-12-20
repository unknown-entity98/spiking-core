"""
make_charts.py — draws every chart used in the READMEs from the saved results.

Run from the results folder:   python make_charts.py
(The raster chart reruns a short simulation; the others only read the csv files.)
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cl_bridge"))
from bursts import burst_state
from lif_culture import BURST_PRESET, FPS, LIFCulture

BLUE, ORANGE, GREY = "#2b6cb0", "#dd6b20", "#718096"


def read(name):
    with open(HERE / name) as f:
        return list(csv.DictReader(f))


def raster():
    """What the culture does: dots are spikes, shaded bands are bursts."""
    seconds = 10
    src = LIFCulture(**BURST_PRESET, seed=1); src.open()
    sp = src.read(0, FPS * seconds).spikes
    t = np.array([s.timestamp / FPS for s in sp]); ch = np.array([s.channel for s in sp])
    state = burst_state((t * 1000).astype(int), ch, seconds * 1000)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.scatter(t, ch, s=2, color=BLUE)
    edges = np.flatnonzero(np.diff(np.r_[0, state.astype(int), 0]))
    for a, b in zip(edges[::2], edges[1::2]):
        ax.axvspan(a / 1000 - 0.03, b / 1000 + 0.03, color=ORANGE, alpha=0.35, lw=0)
    ax.set_xlabel("time (seconds)"); ax.set_ylabel("electrode number")
    ax.set_title("The simulated culture: dots are spikes, orange bands are bursts")
    fig.tight_layout(); fig.savefig(HERE / "m2_raster.png", dpi=150); plt.close(fig)


def baseline_bars():
    rows = {r["loop"]: r for r in read("m3_counter_baseline.csv")}
    ctrl = read("m3_control_no_stim_inhibition.csv")
    ctrl = {r["loop"]: r for r in ctrl}
    labels = ["loop off", "loop on\n(pulses calm cells)", "loop on\n(no calming effect)"]
    vals = [float(rows["off"]["percent_time_in_burst"]), float(rows["on"]["percent_time_in_burst"]),
            float(ctrl["on"]["percent_time_in_burst"])]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    bars = ax.bar(labels, vals, color=[GREY, BLUE, ORANGE])
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.2f}%", ha="center")
    ax.set_ylabel("% of time spent in a burst")
    ax.set_title("The controller only helps if a pulse can calm cells")
    fig.tight_layout(); fig.savefig(HERE / "m3_baseline_bars.png", dpi=150); plt.close(fig)


def tradeoff():
    rows = read("m3_counter_settings.csv")
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for r in rows:
        x, y = float(r["charge_nC"]), float(r["percent_time_in_burst"])
        ax.scatter(x, y, s=60, color=BLUE if r["channels"] == "4" else ORANGE)
        ax.annotate(f"thr {r['threshold_spikes']}", (x, y), fontsize=7, xytext=(4, 3), textcoords="offset points")
    off = float(read("m3_counter_baseline.csv")[0]["percent_time_in_burst"])
    ax.axhline(off, color=GREY, ls="--"); ax.text(ax.get_xlim()[1], off + 0.015, "controller off ", color=GREY, ha="right")
    ax.set_ylim(-0.02, off * 1.15)
    ax.scatter([], [], color=BLUE, label="4 electrodes"); ax.scatter([], [], color=ORANGE, label="1 electrode")
    ax.set_xlabel("charge delivered in 60 s (nC)"); ax.set_ylabel("% of time in a burst")
    ax.set_title("Spend more charge, get calmer: each dot is one setting")
    ax.legend(); fig.tight_layout(); fig.savefig(HERE / "m3_tradeoff.png", dpi=150); plt.close(fig)


def assumption_heatmap():
    path = HERE / "m3_assumption_sweep.csv"
    if not path.exists():
        return
    rows = read(path.name)
    strengths = sorted({float(r["stim_brake"]) for r in rows})
    taus = sorted({float(r["brake_tau_ms"]) for r in rows})
    grid = np.zeros((len(taus), len(strengths)))
    for r in rows:
        grid[taus.index(float(r["brake_tau_ms"])), strengths.index(float(r["stim_brake"]))] = float(r["percent_removed"])
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    im = ax.imshow(grid, cmap="RdYlGn", vmin=-100, vmax=100, origin="lower", aspect="auto")
    ax.set_xticks(range(len(strengths)), [str(s) for s in strengths])
    ax.set_yticks(range(len(taus)), [f"{t:.0f}" for t in taus])
    for i in range(len(taus)):
        for j in range(len(strengths)):
            ax.text(j, i, f"{grid[i, j]:.0f}%", ha="center", va="center", fontsize=9)
    ax.set_xlabel("how strongly a pulse calms cells (assumed)"); ax.set_ylabel("how long it lasts (ms)")
    ax.set_title("Burst time removed by the controller\n(green = helps, red = makes it worse)")
    fig.colorbar(im, label="% removed"); fig.tight_layout()
    fig.savefig(HERE / "m3_assumption_heatmap.png", dpi=150); plt.close(fig)


def loop_diagram():
    """The big picture: culture -> spikes -> controller -> pulses -> culture, with energy counted."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(9, 3.3)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6)
    def box(x, y, w, text, color):
        ax.add_patch(FancyBboxPatch((x, y), w, 1.1, boxstyle="round,pad=0.05", fc=color, ec="#2d3748"))
        ax.text(x + w / 2, y + 0.55, text, ha="center", va="center", fontsize=10)
    box(0.2, 1.9, 2.6, "Simulated culture\n64 electrodes", "#bee3f8")
    box(7.2, 1.9, 2.6, "Controller\ncounter / LIF / ILIF", "#fefcbf")
    box(3.7, 0.1, 2.6, "Energy meter\ncompute + memory + pulses", "#c6f6d5")
    ax.annotate("", (7.2, 2.7), (2.8, 2.7), arrowprops=dict(arrowstyle="->", lw=2))
    ax.text(5, 2.85, "spikes", ha="center", fontsize=10)
    ax.annotate("", (2.8, 2.15), (7.2, 2.15), arrowprops=dict(arrowstyle="->", lw=2, color="#dd6b20"))
    ax.text(5, 1.7, "electric pulses", ha="center", fontsize=10, color="#dd6b20")
    for x in (1.5, 8.5):
        ax.annotate("", (4.6 if x < 5 else 5.4, 1.2), (x, 1.9), arrowprops=dict(arrowstyle="->", color="#718096", ls="--"))
    ax.set_title("The testbed: a closed loop whose full energy cost is counted", fontsize=11)
    fig.tight_layout(); fig.savefig(HERE / "overview_loop.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    loop_diagram(); raster(); baseline_bars(); tradeoff(); assumption_heatmap()
    print("charts written to", HERE)
