#!/usr/bin/env python3
"""Fig. S2 (legit_crossings; Finding 6).
(a) change hours per day; (b) every first-time incident per identity, explained ones stacked above the row line and
unexplained ones below it, so that no marker hides another; per-row counts at the right.
Data: results/figdata/incidents.json (fig_data.py). inc = [t, n, kinds, lag to any change call, lag to a same-service change call]."""
import json
import numpy as np
from matplotlib.lines import Line2D
from chartstyle import *

DG = "#4d4d4d"
FS = 6.5                       # smallest printed text
D_PT = 2.5                     # marker diameter in points
GAP = 0.88                     # minimum centre distance between two markers, in diameters
W_IN = 3.5                     # \columnwidth
L_IN, R_IN = 1.30, 0.40        # left margin (identity names), right margin (counts)
XL = (-4.0, 425.0)             # days since the start of the trace
CX1, CX2 = 1.100, 1.205        # right edge of the explained count, right edge of the unexplained count (axes fraction)


def save_exact(fig, name):
    """save at the exact figure size (no tight bbox), so the PDF is \\columnwidth wide and is not scaled in LaTeX"""
    fig.savefig(FIG / f"{name}.pdf"); fig.savefig(FIG / f"{name}.png", dpi=300); print("wrote", name, fig.get_size_inches())


def swarm(xpt, d):
    """one-sided beeswarm: offsets (pt, >= 0) such that markers of diameter d at (xpt, offset) are at least GAP*d apart."""
    placed = []; off = np.zeros(len(xpt)); m = GAP * d
    for i in np.argsort(xpt, kind="stable"):
        x = xpt[i]; y = 0.0
        while True:
            hit = [yy for xx, yy in placed if abs(xx - x) < m and abs(yy - y) < m and (xx - x) ** 2 + (yy - y) ** 2 < m * m]
            if not hit: break
            y += 0.25
        placed.append((x, y)); off[i] = y
    return off


def main():
    d = json.loads((RES / "figdata/incidents.json").read_text()); ids = {s: v for s, v in d["ids"].items() if v["inc"]}
    t0 = min(v["hours"][0] for v in d["ids"].values() if v["hours"]) * 3600.0
    order = sorted(ids, key=lambda s: (-len(ids[s]["inc"]), ORDER[s]))
    ax_w_pt = (W_IN - L_IN - R_IN) * 72.0; pt_per_day = ax_w_pt / (XL[1] - XL[0])

    # layout of panel (b) in points: rows top to bottom, blue swarm above the row line, red swarm below it
    rows = []; y = 2.5; PAD = 1.3; MIN_HALF = 3.9
    for s in order:
        v = ids[s]; x = np.array([(i[0] - t0) / 86400.0 for i in v["inc"]])
        same = np.array([i[4] <= 3600.0 for i in v["inc"]]); anyc = np.array([i[3] <= 3600.0 for i in v["inc"]])
        ob = swarm(x[same] * pt_per_day, D_PT); orr = swarm(x[~same] * pt_per_day, D_PT)
        up = max(MIN_HALF, (ob.max() + D_PT * 0.75 if len(ob) else 0) + PAD); dn = max(MIN_HALF, (orr.max() + D_PT * 0.75 if len(orr) else 0) + PAD)
        y += up; rows.append(dict(s=s, x=x, same=same, anyc=anyc, ob=ob, orr=orr, y=y, up=up, dn=dn)); y += dn
    tot_y = y + 9.0                                   # extra row for the totals
    H_B = tot_y / 72.0

    # vertical layout of the figure in inches (top to bottom)
    T_TOP, H_A, G_AB, LEG, B_BOT = 0.04, 0.46, 0.05, 0.38, 0.34
    H = T_TOP + H_A + G_AB + LEG + H_B + B_BOT
    fig = plt.figure(figsize=(W_IN, H))
    ax_w = (W_IN - L_IN - R_IN) / W_IN
    a = fig.add_axes([L_IN / W_IN, (H - T_TOP - H_A) / H, ax_w, H_A / H])
    b = fig.add_axes([L_IN / W_IN, B_BOT / H, ax_w, H_B / H])

    # (a) change hours per day
    ch = np.array([h for h, c in d["calls_per_hour"]], float) * 3600.0
    days = ((ch - t0) / 86400.0).astype(int); u, w = np.unique(days, return_counts=True)
    a.bar(u + 0.5, w, width=1.0, color=DG, lw=0)
    a.set_xlim(*XL); a.set_ylim(0, 15); a.set_yticks([0, 5, 10, 15]); a.tick_params(axis="x", labelbottom=False)
    a.set_ylabel("change hours\nper day", rotation=0, ha="right", va="center", fontsize=7, labelpad=4)
    a.grid(True, axis="x", alpha=0.25, lw=0.5); spines(a); tag(a, "(a)", y=0.95)

    # (b) incidents per identity
    for r in rows:
        v = ids[r["s"]]; x0 = (v["hours"][0] * 3600 - t0) / 86400.0; x1 = (v["hours"][1] * 3600 - t0) / 86400.0
        b.add_patch(plt.Rectangle((x0, r["y"] - r["up"] + 0.6), x1 - x0, r["up"] + r["dn"] - 1.2, color="0.92", lw=0, zorder=0))
        b.plot(XL, [r["y"], r["y"]], color="0.80", lw=0.35, zorder=1)
        x, same, anyc = r["x"], r["same"], r["anyc"]
        yb = r["y"] - D_PT * 0.75 - r["ob"]                     # above the line (axis is inverted)
        b.scatter(x[same], yb, s=D_PT ** 2, color=BLUE, edgecolor="white", lw=0.25, zorder=3)
        xr = x[~same]; yr = r["y"] + D_PT * 0.75 + r["orr"]; oth = anyc[~same]
        b.scatter(xr[oth], yr[oth], s=D_PT ** 2, facecolor="white", edgecolor=RED, lw=0.6, zorder=3)
        b.scatter(xr[~oth], yr[~oth], s=(D_PT * 1.05) ** 2, color=RED, marker="x", lw=0.7, zorder=4)
        ne = int(same.sum()); nn = int((~same).sum())
        b.text(CX1, r["y"], f"{ne}", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=FS, color=BLUE)
        b.text(CX1, r["y"], " /", transform=b.get_yaxis_transform(), ha="left", va="center", fontsize=FS, color="0.3")
        b.text(CX2, r["y"], f"{nn}", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=FS, color=RED)
    ty = tot_y - 4.6; NE = sum(int(r["same"].sum()) for r in rows); NN = sum(int((~r["same"]).sum()) for r in rows)
    b.plot([1.02, CX2 + 0.005], [ty - 4.3, ty - 4.3], transform=b.get_yaxis_transform(), color="0.5", lw=0.4, clip_on=False)
    b.text(CX1, ty, f"{NE}", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=FS, color=BLUE)
    b.text(CX1, ty, " /", transform=b.get_yaxis_transform(), ha="left", va="center", fontsize=FS, color="0.3")
    b.text(CX2, ty, f"{NN}", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=FS, color=RED)
    b.text(-0.02, ty, "all 13 identities", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=FS, color="0.2", style="italic")
    b.set_yticks([r["y"] for r in rows]); b.set_yticklabels([pub(r["s"]) for r in rows], fontsize=FS)
    b.tick_params(axis="y", length=0, pad=3)
    b.set_ylim(tot_y, 0); b.set_xlim(*XL)
    b.set_xlabel("days since the start of the trace", labelpad=1.5); b.grid(True, axis="x", alpha=0.25, lw=0.5)
    spines(b); tag(b, "(b)", y=0.992)

    # legend above (b)
    hs = [Line2D([], [], ls="", marker="o", color=BLUE, mec="white", mew=0.25, ms=D_PT * 1.3, label="explained, change call on the same service at most 1 h before"),
          Line2D([], [], ls="", marker="o", mfc="white", mec=RED, mew=0.6, ms=D_PT * 1.3, label="not explained, change call on another service only"),
          Line2D([], [], ls="", marker="x", color=RED, mew=0.7, ms=D_PT * 1.35, label="not explained, no change call within 1 h before")]
    fig.legend(handles=hs, loc="lower left", bbox_to_anchor=(0.012, (B_BOT + H_B + 0.035) / H), ncol=1, frameon=False, fontsize=FS,
               handletextpad=0.3, borderaxespad=0.0, labelspacing=0.22, borderpad=0.0, handlelength=1.2)
    b.text(CX2, 1.0 + 0.04 / H_B, "expl. / not", transform=b.transAxes, fontsize=FS, ha="right", va="bottom", color="0.2")
    save_exact(fig, "legit_crossings")

    # numbers for the text
    print("incidents", NE + NN, "explained same service", NE, "not", NN, "no change call at all", sum(int((~r["anyc"]).sum()) for r in rows))
    for r in rows:
        print(f"  {pub(r['s']):30s} total {len(r['x']):3d}  explained {int(r['same'].sum()):3d}  not {int((~r['same']).sum()):3d}  of which no change at all {int((~r['anyc']).sum()):2d}")


if __name__ == "__main__":
    main()
