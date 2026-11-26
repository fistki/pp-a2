#!/usr/bin/env python3
"""Fig. 6 (scenario_heatmap_v3): event detection per scenario at one alert per identity-day, fixed-boundary protocol.

Layout: scenarios are rows and the four methods are columns in the order of Table III, so that scenario names stay
horizontal and every cell value prints with two decimals at 6.5 pt.
  (a) the 15 scenarios that stay within the victim's own actions, (b) the 23 that leave them, G1 on the left, G2 on the right.
  Rows are grouped by corpus set (bracket on the left: G1 = corpus v5, G2 = corpus v7, PAYS = the separate payload-structure set),
  then by family (replays SC and FL first, then the synthetic families), then by name. SC and FL rows of G1 and G2 line up.
  The last row of each block is the mean over its scenarios, the value Table III reports (rounded to two decimals here).
Data: results/ladder/budget_summary.md, block "budget 1.000" (scenario table and the two "mean over" lines).
usage: fig_scenario_heatmap.py"""
import re
import numpy as np
import matplotlib as mpl
from matplotlib.patches import Rectangle
from chartstyle import *

NAME = "scenario_heatmap_v3"
W = 7.16                                       # \textwidth; the figure is built at print size and saved without cropping
FS = 6.5                                       # smallest printed text (cell values, row labels, method names, colour-bar ticks)
FT = 7.0                                       # block titles
M = ["TPP-3S", "DeepCASE", "AIRTAG", "Ambit"]  # column order of Table III
MD = {"TPP-3S": "TPP-3S", "DeepCASE": "DeepCASE", "AIRTAG": "AIRTAG", "Ambit": "Ours"}
SETS = {"v5": "G1", "v7": "G2", "pay_struct": "PAYS"}
SET_RANK = {"v5": 0, "v7": 1, "pay_struct": 2}
FAM_RANK = {"SC": 0, "FL": 1, "WR": 2, "AX": 2, "B": 3, "CS": 4, "A-COH": 5, "PAYS": 6}   # replays first, then synthetic families
# scenario-id suffixes that are identity fragments -> victim role (target_nhi_name in synthesized_attacks_v7.json and
# synthesized_attacks_pay_struct.json); printed through pub() only. The victim column of the md is checked against them.
VICTIM = {"analytics": "analytics-lambda-role", "app-platform": "app-platform-role",
          "marketplace": "marketplace-lambda-role", "admin": "admin-sso-role",
          "ecstaskexec": "ecs-task-exec-role", "secaudit": "secaudit-role"}
WITHIN = 0.95                                  # share of attack events whose action the victim has used (column "in-vocab")


def load():
    t = (RES / "ladder/budget_summary.md").read_text(); blk = t.split("## budget 1.000")[1].split("## budget 10")[0]
    rows = []
    for l in blk.splitlines():
        if not re.match(r"\| (v5|v7|pay_struct):", l): continue
        c = [x.strip() for x in l.split("|")[1:-1]]
        st, sid = c[0].split(":"); fam = re.match(r"(A-COH|PAYS|SC|FL|CS|WR|AX|B)-", sid).group(1)
        lab = sid
        if fam in ("A-COH", "PAYS"):
            sfx = sid[len(fam) + 1:]; vic = VICTIM[sfx]
            assert vic.startswith(c[1]), (sid, c[1], vic)
            lab = f"{fam}-{pub(vic)}"
        rows.append(dict(set=st, sid=sid, fam=fam, lab=lab, inv=float(c[2]), v=[float(x) for x in c[3:7]]))
    means = {}
    for key, n in (("within-range", 15), ("out-of-range", 23)):
        m = re.search(rf"- mean over {key} \(n={n}\): " + ", ".join(rf"{re.escape(MD[k])} ([\d.]+)" for k in M), blk)
        means[key] = [float(x) for x in m.groups()]
    return rows, means


def order(rs):
    return sorted(rs, key=lambda r: (SET_RANK[r["set"]], FAM_RANK[r["fam"]], r["lab"].lower()))


def layout(rs, gap_fam=0.18, gap_set=0.45):
    """y position (row units, top = 0) of each row, and the extent of each set group"""
    y, ys, groups, prev = 0.0, [], [], None
    for r in rs:
        if prev is not None:
            y += 1.0 + (gap_set if r["set"] != prev["set"] else gap_fam if r["fam"] != prev["fam"] else 0.0)
        if prev is None or r["set"] != prev["set"]: groups.append([r["set"], y, y])
        groups[-1][2] = y; ys.append(y); prev = r
    return ys, groups


def text_w(fig, s, fs):
    t = fig.text(0, 0, s, fontsize=fs); w = t.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi; t.remove(); return w


def main():
    rows, means = load()
    win = order([r for r in rows if r["inv"] >= WITHIN]); out = [r for r in rows if r["inv"] < WITHIN]
    o1 = order([r for r in out if r["set"] == "v5"]); o2 = order([r for r in out if r["set"] == "v7"])
    assert (len(win), len(o1) + len(o2)) == (15, 23) and not [r for r in out if r["set"] == "pay_struct"]
    for key, rs in (("within-range", win), ("out-of-range", o1 + o2)):          # the printed means are those of Table III
        rec = np.mean([r["v"] for r in rs], axis=0); assert np.all(np.abs(rec - np.array(means[key])) < 0.0015), (key, rec, means[key])
    panels = [win, o1, o2]; Y = [layout(p) for p in panels]
    gap_mean = 0.5; ymean = max(Y[0][0][-1], Y[2][0][-1]) + 1.0 + gap_mean      # mean rows of (a) and (b) on one line
    nrow = ymean + 1.0

    cmap = mpl.colormaps["Blues"]; norm = mpl.colors.Normalize(0, 1)
    RH = 0.100                                   # row height (in)
    TOP = 0.40                                   # block title and the two staggered lines of method names
    BOT = 0.03
    H = TOP + nrow * RH + BOT
    fig = plt.figure(figsize=(W, H))
    labw = [max(text_w(fig, r["lab"], FS) for r in p) for p in panels]
    labw[2] = max(labw[2], text_w(fig, "mean of the 23", FS)); labw[0] = max(labw[0], text_w(fig, "mean of the 15", FS))
    BR = 0.15                                    # bracket column with the set name
    LP = 0.045                                   # pad between row label and cells
    GAP = 0.10                                   # between panels
    L0, R0 = 0.025, 0.015
    cw = (W - L0 - R0 - 2 * GAP - sum(labw) - 3 * (BR + LP)) / 12.0
    x = L0; axes = []
    for k, p in enumerate(panels):
        x += BR + labw[k] + LP
        ax = fig.add_axes([x / W, BOT / H, 4 * cw / W, nrow * RH / H]); axes.append(ax)
        x += 4 * cw + GAP
    for ax, p, (ys, groups), lw in zip(axes, panels, Y, labw):
        ax.set_xlim(0, 4); ax.set_ylim(nrow, 0); ax.axis("off")
        cells = [(r["lab"], r["v"], y, False) for r, y in zip(p, ys)]
        if p is win: cells.append(("mean of the 15", means["within-range"], ymean, True))
        if p is o2: cells.append(("mean of the 23", means["out-of-range"], ymean, True))
        for lab, v, y, mean in cells:
            for j in range(4):
                ax.add_patch(Rectangle((j, y), 1, 1, facecolor=cmap(norm(v[j])), edgecolor="white", lw=0.4))
                ax.text(j + 0.5, y + 0.53, f"{v[j]:.2f}", ha="center", va="center", fontsize=FS, color="white" if v[j] >= 0.55 else "0.12",
                        fontweight="bold" if mean else "normal")
            ax.text(-LP / cw, y + 0.53, lab, ha="right", va="center", fontsize=FS, color="0.1", style="italic" if mean else "normal")
        bx = -(LP + lw + 0.05) / cw                 # set bracket
        for st, y0, y1 in groups:
            ax.plot([bx, bx], [y0 + 0.08, y1 + 0.92], color="0.35", lw=0.6, clip_on=False, solid_capstyle="butt")
            for yy in (y0 + 0.08, y1 + 0.92): ax.plot([bx, bx + 0.035 / cw], [yy, yy], color="0.35", lw=0.6, clip_on=False)
            ax.text(bx - 0.03 / cw, (y0 + y1 + 1) / 2, SETS[st], rotation=90, ha="right", va="center", fontsize=FS, color="0.1")
        for j, m in enumerate(M):                   # method names, staggered on two lines (they are wider than a column)
            ax.text(j + 0.5, -0.25 if j % 2 else -1.2, m, ha="center", va="bottom", fontsize=FS, color="0.1")
    xa = axes[0].get_position().x0 - (BR + labw[0] + LP) / W
    xb = axes[1].get_position().x0 - (BR + labw[1] + LP) / W
    ty = (BOT + nrow * RH + TOP - 0.02) / H
    fig.text(xa, ty, "(a)", fontsize=FT, fontweight="bold", va="top", color="0.1")
    fig.text(xa + 0.2 / W, ty, "within the victim's own actions, 15 scenarios", fontsize=FT, va="top", color="0.1")
    fig.text(xb, ty, "(b)", fontsize=FT, fontweight="bold", va="top", color="0.1")
    fig.text(xb + 0.2 / W, ty, "outside the victim's own actions, 23 scenarios", fontsize=FT, va="top", color="0.1")
    # colour bar, horizontal, in the free space under the G1 rows of (b)
    yb = (Y[1][0][-1] + 1.0 + ymean) / 2.0 - 0.6                               # row units, between the last G1 row and the mean line
    p1 = axes[1].get_position(); cax = fig.add_axes([p1.x0, (BOT + (nrow - yb) * RH) / H, p1.width, 0.07 / H])
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal", ticks=[0, 0.25, 0.5, 0.75, 1.0])
    cb.ax.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"]); cb.ax.tick_params(labelsize=FS, length=2, width=0.5, pad=1.0)
    cb.outline.set_linewidth(0.5)
    cax.text(-LP / (4 * cw), 0.5, "event detection", transform=cax.transAxes, ha="right", va="center", fontsize=FS, color="0.1")
    fig.savefig(FIG / f"{NAME}.pdf"); fig.savefig(FIG / f"{NAME}.png", dpi=300)
    print("wrote", NAME, f"{W:.2f} x {H:.2f} in, cell {cw:.3f} x {RH:.3f} in, label widths", [f"{v:.2f}" for v in labw])
    for p in panels: print([r["lab"] for r in p])


if __name__ == "__main__":
    main()
