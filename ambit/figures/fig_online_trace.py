#!/usr/bin/env python3
"""Fig. S5 (online_trace): thresholds of the three slot groups and crossing events over time, online at b = 1/7.

Encoding
  thresholds  steps over time, action dotted, target dashed, value solid (colour policy, redundant to the hue)
              a threshold of exactly zero is drawn in a band below the zero line, one level per group
              (action, target, value from top to bottom), so that lines at zero do not hide each other or the spine
  crossings   one marker per crossing event at its stored score, the highest score among the groups that crossed
              (fig_data.py stores max(su[g] for g in crossed groups) and the list of crossed groups, not each group's score);
              the marker is that of each group that crossed, so an event that crossed in two groups carries both
              markers, one inside the other. Such an event lies above the threshold of every group it crossed in.
Data: results/figdata/online_<identity>.json (fig_data.py online(), b = 1/7 per identity-day).
usage: fig_online_trace.py"""
import json
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.legend_handler import HandlerTuple
from chartstyle import *

NAME = "online_trace"
W = 3.5                                        # \columnwidth; built at print size and saved without cropping
FS = 6.5
FD = RES / "figdata"
IDS = ("app-platform-role", "service-role-ecs", "ecs-task-exec-role")
GROUPS = ("act", "tgt", "val")
GNAME = {"act": "action", "tgt": "target", "val": "value"}
GLS = {"act": (0, (1, 1.2)), "tgt": (0, (3.2, 1.6)), "val": "-"}   # colour policy: action dotted, target dashed, value solid
GMK = {"act": "^", "tgt": "s", "val": "o"}                          # and action triangle, target square, value circle
ZERO = {"act": -0.75, "tgt": -1.5, "val": -2.25}                   # drawing level of a threshold of exactly zero
YLO, YHI = -2.9, 17.0
MS = {"act": 3.6, "tgt": 3.1, "val": 3.3}                           # single-group marker sizes (pt), similar visual area
STACK = {"act": 6.2, "tgt": 4.4, "val": 2.5}                       # sizes when markers of several groups are stacked
EDGE = dict(mec="0.15", mew=0.3)


def mk(ax, x, y, g, ms, z):
    ax.plot([x], [y], ls="", marker=GMK[g], ms=ms, mfc=GCOL[g], zorder=z, clip_on=False, **EDGE)


def panel(ax, short, tagtext):
    d = json.loads((FD / f"online_{short}.json").read_text()); tr = np.array(d["trace"], float); t0 = d["t0"]
    x = (tr[:, 0] - t0) / 86400.0; xend = (d["t1"] - t0) / 86400.0
    ax.axhspan(YLO, -0.35, color="0.955", lw=0, zorder=0)
    ax.axhline(0, color="0.6", lw=0.5, zorder=0.5)
    for k, g in enumerate(("val", "tgt", "act")):                 # value drawn first, action on top
        j = 1 + GROUPS.index(g); y = np.where(tr[:, j] > 0, tr[:, j], ZERO[g])
        ax.plot(np.r_[x, xend], np.r_[y, y[-1]], color=GCOL[g], lw=0.9, ls=GLS[g], drawstyle="steps-post", zorder=2 + 0.1 * k)
    cr = d["cross"]
    for c in cr:
        cx = (c[0] - t0) / 86400.0; gs = [g for g in GROUPS if g in c[2]]
        if len(gs) == 1: mk(ax, cx, c[3], gs[0], MS[gs[0]], 4)
        else:
            for k, g in enumerate(gs): mk(ax, cx, c[3], g, STACK[g], 4 + 0.1 * k)
    ax.set_xlim(0, xend); ax.set_ylim(YLO, YHI); ax.set_yticks([0, 5, 10, 15]); ax.set_ylabel("score", labelpad=2)
    ax.grid(True, axis="x", alpha=0.25, lw=0.5); [ax.axhline(v, color="0.5", alpha=0.25, lw=0.5, zorder=0.4) for v in (5, 10, 15)]
    ax.tick_params(labelsize=FS, length=2.5, width=0.5, pad=1.5); spines(ax)
    tag(ax, tagtext); ax.text(0.985, 0.93, f"{len(cr)} crossing events", transform=ax.transAxes, fontsize=FS, va="top", ha="right", color="0.32", style="italic")
    return len(cr)


def main():
    PH, PG, TOPL, BOTM, LM, RM = 0.86, 0.17, 0.36, 0.30, 0.33, 0.06    # panel height, gap, legend band, x label band, margins (in)
    H = TOPL + 3 * PH + 2 * PG + BOTM
    fig = plt.figure(figsize=(W, H)); axes = []
    for k in range(3):
        y0 = BOTM + (2 - k) * (PH + PG)
        axes.append(fig.add_axes([LM / W, y0 / H, (W - LM - RM) / W, PH / H]))
    n = [panel(ax, s, f"({'abc'[k]}) {pub(s)}") for k, (ax, s) in enumerate(zip(axes, IDS))]
    axes[-1].set_xlabel("days since the identity's first event", labelpad=1.5)
    for ax in axes[:-1]: ax.set_xlabel("")
    # legend: one row for the thresholds, one for the crossing events
    L = lambda g: Line2D([], [], color=GCOL[g], lw=0.9, ls=GLS[g])
    P = lambda g, ms: Line2D([], [], ls="", marker=GMK[g], ms=ms, mfc=GCOL[g], **EDGE)
    ytop = 1.0 - 0.01 / H; xl = (LM + 0.62) / W
    kw = dict(frameon=False, fontsize=FS, handletextpad=0.4, columnspacing=1.0, borderaxespad=0, borderpad=0)
    l1 = fig.legend([L(g) for g in GROUPS], [GNAME[g] for g in GROUPS], loc="upper left", bbox_to_anchor=(xl, ytop), ncol=3, handlelength=2.4, **kw)
    l2 = fig.legend([P(g, MS[g]) for g in GROUPS] + [(P("tgt", STACK["tgt"]), P("val", STACK["val"]))], [GNAME[g] for g in GROUPS] + ["target and value"],
                    loc="upper left", bbox_to_anchor=(xl, ytop - 0.165 / H), ncol=4, handlelength=1.0, handler_map={tuple: HandlerTuple(ndivide=1, pad=0)}, **kw)
    fig.add_artist(l1)
    for y, s in ((ytop, "threshold"), (ytop - 0.165 / H, "crossing event")):
        fig.text(xl - 0.06 / W, y - 0.004 / H, s, fontsize=FS, ha="right", va="top", color="0.1")
    fig.align_ylabels(axes)
    fig.savefig(FIG / f"{NAME}.pdf"); fig.savefig(FIG / f"{NAME}.png", dpi=300)
    print("wrote", NAME, f"{W:.2f} x {H:.2f} in", "crossing events", n)


if __name__ == "__main__":
    main()
