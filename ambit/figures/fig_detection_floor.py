#!/usr/bin/env python3
"""Fig. S6 (detection_floor; Sec. VII, an adversary inside the boundary).
Data: results/floor/floor.json (excess_floor.py). For each identity active on at least 30 days and its most
frequent action in the training part:
  x = actions[freq]["1h"]["level"]  median number of calls of that action per clock hour, over the hours in which the identity
                                    issues it at least once, after the first 14 days of the action's series ("normal volume");
  y = actions[freq]["1h"]["k_30d"]  floor: smallest hourly excess over the median of the preceding 14 days (336 hours, empty hours
                                    counted as zero) that benign traffic reaches at most once per 30 days (consecutive hours merged).
Colour = the criterion set in advance (floor at most 50 calls an hour); marker shape = floor above the normal volume or not."""
import json
import numpy as np
from matplotlib.lines import Line2D
from chartstyle import *

DG = "#4d4d4d"
FS = 6.5
W_IN, H_IN = 3.5, 2.5
L_IN, B_IN, AX_W, AX_H = 0.54, 0.34, 2.90, 1.72   # axes box in inches
CRIT = 50.0                       # calls an hour, set in advance
ZERO = 0.45                       # where a floor of zero is drawn (pseudo tick "0")
# label placement: name -> (x, y, ha, leader); x, y in data coordinates; leader = point on the label box where the leader starts (relpos)
LAB = {
    "admin-sso-role":           (19.0, 1071.0, "left", False),
    "service-role-ecs":         (315.0, 980.0, "center", False),
    "ecs-task-exec-role":       (22.0, 155.0, "center", False),
    "analytics-lambda-role":    (0.78, 260.0, "left", (0.42, 0.1)),
    "service-role-autoscaling": (17.0, 27.0, "right", (1.0, 0.55)),
    "app-platform-role":        (204.0, 14.5, "center", False),
    "service-role-elb":         (2.0, 10.0, "center", (0.5, 0.1)),
    "service-role-sso":         (1.9, 0.92, "left", (0.0, 0.6)),
    "secaudit-role":            (18.5, 1.0, "left", False),
    "service-role-devopsguru":  (2.6, ZERO, "left", False),
}


def main():
    F = json.loads((RES / "floor/floor.json").read_text()); rows = []
    for s, r in F.items():
        if not r.get("freq"): continue
        o = r["actions"][r["freq"]]
        if "1h" not in o: continue
        rows.append((pub(s), o["1h"]["level"], o["1h"]["k_30d"], o.get("1m", {}).get("k_30d"), o.get("n_regime"), o.get("n_transient"), r["active_days"], r["freq"]))

    fig = plt.figure(figsize=(W_IN, H_IN))
    ax = fig.add_axes([L_IN / W_IN, B_IN / H_IN, AX_W / W_IN, AX_H / H_IN])
    xx = np.array([0.3, 3000.0])
    ax.plot(xx, xx, color="0.3", lw=0.6, ls=(0, (4, 2)), zorder=1)
    ax.axhline(CRIT, color="0.3", lw=0.6, ls=(0, (1, 1.5)), zorder=1)
    for nm, lv, k, *_ in rows:
        y = k if k > 0 else ZERO
        c = BLUE if k <= CRIT else DG; m = "D" if k > lv else "o"
        ax.scatter([lv], [y], s=20 if m == "o" else 15, marker=m, color=c, edgecolor="k", lw=0.5, zorder=3)
        tx, ty, ha, lead = LAB[nm]
        ax.annotate(nm, (lv, y), xytext=(tx, ty), textcoords="data", fontsize=FS, color="0.15", ha=ha, va="center", zorder=4,
                    arrowprops=dict(arrowstyle="-", color="0.45", lw=0.4, shrinkA=0.8, shrinkB=3.0, relpos=lead, patchA=None) if lead else None)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.7, 900); ax.set_ylim(0.3, 2000)
    yt = [1, 10, 100, 1000]; ax.set_yticks([ZERO] + yt); ax.set_yticklabels(["0"] + [f"$10^{{{int(np.log10(v))}}}$" for v in yt])
    ax.yaxis.set_minor_locator(plt.matplotlib.ticker.LogLocator(subs=np.arange(2, 10), numticks=12))
    ax.set_yticks([v for v in ax.get_yticks(minor=True) if v >= 1.0], minor=True)
    ax.set_xlabel("normal calls per hour of the most frequent action (log)", labelpad=1.5)
    ax.set_ylabel("detection floor, extra calls\nper hour (log)", labelpad=2)
    ax.grid(True, which="major", alpha=0.25, lw=0.5); spines(ax)
    # axis break between the pseudo zero and 1
    for yb in (0.62, 0.66):
        ax.plot([-0.012, 0.012], [yb, yb * 1.06], transform=ax.get_yaxis_transform(), color="0.5", lw=0.6, clip_on=False, zorder=5)
    hs = [Line2D([], [], ls="", marker="o", color=BLUE, mec="k", mew=0.5, ms=4.2, label=f"floor at most {CRIT:.0f} calls/h"),
          Line2D([], [], ls="", marker="o", color=DG, mec="k", mew=0.5, ms=4.2, label=f"floor above {CRIT:.0f} calls/h"),
          Line2D([], [], color="0.3", lw=0.6, ls=(0, (1, 1.5)), label=f"{CRIT:.0f} calls/h"),
          Line2D([], [], ls="", marker="o", mfc="white", mec="k", mew=0.5, ms=4.2, label="floor at most the normal volume"),
          Line2D([], [], ls="", marker="D", mfc="white", mec="k", mew=0.5, ms=3.6, label="floor above the normal volume"),
          Line2D([], [], color="0.3", lw=0.6, ls=(0, (4, 2)), label="floor = normal volume")]
    fig.legend(handles=hs, loc="lower left", bbox_to_anchor=(L_IN / W_IN, (B_IN + AX_H + 0.06) / H_IN), ncol=2, frameon=False, fontsize=FS, handlelength=1.6,
               handletextpad=0.35, columnspacing=1.0, labelspacing=0.25, borderaxespad=0.0, borderpad=0.0)
    fig.savefig(FIG / "detection_floor.pdf"); fig.savefig(FIG / "detection_floor.png", dpi=300); print("wrote detection_floor", fig.get_size_inches())

    print(f"{'identity':26s} {'days':>4s} {'normal/h':>8s} {'floor/h':>7s} {'<=50':>5s} {'>normal':>7s} {'floor 1m':>8s} {'persist/short':>13s}")
    for nm, lv, k, k1m, nr, nt, ad, fq in sorted(rows, key=lambda r: r[2]):
        print(f"{nm:26s} {ad:4d} {lv:8.0f} {k:7.0f} {str(k <= CRIT):>5s} {str(k > lv):>7s} {('--' if k1m is None else f'{k1m:.0f}'):>8s} {nr:>6}/{nt:<6}")
    print("floor <= 50:", sum(1 for r in rows if r[2] <= CRIT), "of", len(rows), "; floor > normal:", sum(1 for r in rows if r[2] > r[1]),
          "; 1m floor <= 10:", sum(1 for r in rows if r[3] is not None and r[3] <= 10), "; with benign excess events:", [r[0] for r in rows if (r[4] or 0) + (r[5] or 0) > 0])


if __name__ == "__main__":
    main()
