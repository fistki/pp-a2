#!/usr/bin/env python3
"""Fig. 2 (growth_volume): (a) growth of each identity's set of (action, target kind) pairs, (b) events per active day.
usage: fig_growth_volume.py"""
import json
import numpy as np
from matplotlib.lines import Line2D
from chartstyle import *

plt.rcParams["legend.fontsize"] = 6.5
FD = RES / "figdata"
DGREY, GOLD = "#4d4d4d", "#9a7b1c"
OTHER = "0.75"                                    # the other identities, drawn under the highlighted ones
HI = {"app-platform-role": (BLUE, "o"), "service-role-ecs": (DGREY, "s"), "secaudit-role-b": (GOLD, "^")}
W, H = 3.5, 4.40                                  # inches; column figure (4.75 before 2026-11-23: panels (a) and (b) lowered to save space)


def pdf_width(fig):
    import io, re
    buf = io.BytesIO(); fig.savefig(buf, format="pdf", bbox_inches="tight", pad_inches=0.01)
    m = re.search(rb"/MediaBox \[\s*([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", buf.getvalue()); return (float(m[3]) - float(m[1])) / 72.0


def ax_in(fig, l, b, w, h, **kw):
    """Axes placed in inches from the bottom left of the figure."""
    return fig.add_axes([l / W, b / H, w / W, h / H], **kw)


def load():
    G = {}
    for f in sorted(FD.glob("growth_*.json"), key=lambda f: ORDER[f.stem[len("growth_"):]]):
        s = f.stem[len("growth_"):]; G[s] = np.array(json.loads(f.read_text())["days"], float)
    return G                                          # columns: day since first event, events that day, distinct actions so far, distinct (action, kind) so far


def main(right_pad=0.0):
    G = load(); fig = plt.figure(figsize=(W, H))
    L = 0.47; R = W - 0.03 - right_pad                 # left edge of (a) and right edge of both panels, inches
    rug = ax_in(fig, L, 3.97, R - L, 0.33); a = ax_in(fig, L, 2.80, R - L, 1.12, sharex=rug)
    long = [s for s, x in G.items() if len(x) >= 30]
    # (a) share of the final set reached by each day
    d90 = {}
    for s in sorted(long, key=lambda s: s in HI):
        x = G[s]; frac = x[:, 3] / x[-1, 3]; d90[s] = x[np.argmax(frac >= 0.9), 0]
        c, m = HI.get(s, (OTHER, None))
        a.plot(x[:, 0], frac, color=c, lw=1.1 if s in HI else 0.65, drawstyle="steps-post", zorder=3 if s in HI else 2, solid_joinstyle="miter")
    med = float(np.median(list(d90.values())))
    a.axhline(0.9, color="0.15", lw=0.6, ls=(0, (1, 1.5)), zorder=1)
    a.plot([med, med], [0, 0.9], color="0.15", lw=0.7, ls=(0, (3, 2)), zorder=1)
    a.text(med + 8, 0.012, f"median day {med:.0f}", fontsize=6.5, color="0.15", ha="left", va="bottom")
    # day on which each identity first holds 90% of its final set: a tick on the 0.9 line, in the identity's own marker if highlighted
    oth = [d90[s] for s in long if s not in HI]
    a.scatter(oth, [0.9] * len(oth), marker="|", s=26, color="0.3", lw=0.9, zorder=4)
    n0 = sum(1 for v in oth if v == 0)
    if n0 > 1: a.text(-3, 0.868, f"\u00d7{n0}", fontsize=6.5, color="0.15", ha="center", va="top", zorder=6)      # identities sharing the tick at day 0
    for s, (c, m) in HI.items():
        a.scatter([d90[s]], [0.9], marker=m, s=20, color=c, edgecolor="white", lw=0.5, zorder=5)
    a.set_ylim(0, 1.04); a.set_xlim(-20, 425); a.set_yticks([0, 0.25, 0.5, 0.75, 0.9, 1.0]); a.set_yticklabels(["0", "0.25", "0.5", "0.75", "0.9", "1"])
    a.set_ylabel("share of final\n(action, target kind) pairs", labelpad=2); a.set_xlabel("days since the identity's first event", labelpad=1)
    a.grid(True, alpha=0.25, lw=0.5); spines(a)
    # strip above (a): one row per highlighted identity, a line over its trace and a tick on each day it issued a pair for the first time
    for k, (s, (c, m)) in enumerate(HI.items()):
        x = G[s]; new = x[np.diff(np.r_[0, x[:, 3]]) > 0, 0]; yk = len(HI) - 1 - k
        rug.plot([x[0, 0], x[-1, 0]], [yk, yk], color="0.8", lw=0.7, zorder=1, solid_capstyle="butt")
        rug.scatter(new, [yk] * len(new), marker="|", s=22, color=c, lw=0.9, zorder=3)
        xe = x[-1, 0] + 9
        rug.scatter([xe], [yk], marker=m, s=14, color=c, lw=0, zorder=3, clip_on=False)
        rug.text(xe + 6, yk, pub(s), fontsize=6.5, color=c, ha="left", va="center")
    rug.set_ylim(-0.6, len(HI) - 0.4); rug.set_yticks([]); rug.tick_params(axis="x", labelbottom=False, length=0)
    rug.set_ylabel("first-time\npairs", labelpad=2, fontsize=6.5); spines(rug)
    for sp in ("top", "right"): rug.spines[sp].set_visible(False)
    rug.grid(True, axis="x", alpha=0.25, lw=0.5)
    tag(rug, "(a)", x=-0.135, y=1.12)
    # (b) events per active day, one row per identity, highest median at the top
    order = sorted(G, key=lambda s: np.median(G[s][:, 1]))
    Lb = 1.30; b = ax_in(fig, Lb, 0.30, R - Lb - 0.42, 2.10)
    bp = b.boxplot([G[s][:, 1] for s in order], orientation="horizontal", widths=0.62, patch_artist=True, whis=1.5, showfliers=True,
                   flierprops=dict(marker="o", ms=1.6, mfc="0.55", mec="none", alpha=0.6), medianprops=dict(color="0.05", lw=1.1, solid_capstyle="butt"),
                   whiskerprops=dict(color="0.35", lw=0.6), capprops=dict(color="0.35", lw=0.6))
    for p in bp["boxes"]: p.set(facecolor="0.88", edgecolor="0.3", lw=0.6)          # neutral: blue is reserved for app-platform-role in (a)
    b.set_xscale("log"); b.set_xlim(0.7, 6e4); b.set_ylim(0.4, len(order) + 0.6)
    b.set_yticks(range(1, len(order) + 1)); b.set_yticklabels([pub(s) for s in order], fontsize=6.5); b.tick_params(axis="y", length=0, pad=2)
    b.set_xlabel("events per active day (log)", labelpad=1); b.grid(True, axis="x", alpha=0.25, lw=0.5); spines(b)
    for i, s in enumerate(order):
        b.text(1.0 + 0.03 / (R - Lb - 0.42) + 0.0, i + 1, f"{np.median(G[s][:, 1]):,.0f}", transform=b.get_yaxis_transform(), fontsize=6.5, ha="left", va="center", color="0.15")
    b.text(1.0 + 0.03 / (R - Lb - 0.42), len(order) + 0.75, "median", transform=b.get_yaxis_transform(), fontsize=6.5, ha="left", va="bottom", color="0.15")
    tag(b, "(b)", x=-(Lb - 0.03) / (R - Lb - 0.42), y=1.035)
    return fig, d90, med, G, order


def run():
    fig, d90, med, G, order = main()
    d = 3.5 - pdf_width(fig)
    if abs(d) > 0.002: plt.close(fig); fig, d90, med, G, order = main(right_pad=-d)
    save(fig, "growth_volume")
    print("day to 90%:", {pub(s): int(v) for s, v in sorted(d90.items(), key=lambda kv: kv[1])}, "median", med)
    print("medians per active day:", {pub(s): float(np.median(G[s][:, 1])) for s in order[::-1]})


if __name__ == "__main__":
    run()
