#!/usr/bin/env python3
"""Fig. 8 (ablate_uniform): one shared per-event rate against the per-identity budget, per identity.
Data: results/ladder/ablate_common.json (ablate_table.py over ablate.json of ladder_ablate.py, X7), read only.
x = rho = n / span_days from online4.json, events per elapsed day (not per active day).
Incidents per 30 days are counted before attribution, as in budget_curve and Table IV.
service-role-eks (judged for less than a day) is omitted, as in budget_curve.
2026-11-20: shared rate in dark grey squares (colour policy); b = 1 as an open ring and b = 1/7 as a smaller filled dot drawn on top,
so coincident values stay visible; x axis named per elapsed day; y axis of (b) linear below 1 and logarithmic above, with a
'not judged' pseudo row below zero; weakest identities labelled in (a). Built at 3.5 in, saved without a tight bounding box."""
import json
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from chartstyle import RES, FIG, BLUE, pub, spines, tag

DGREY = "#4d4d4d"
J = json.loads((RES / "ladder/ablate_common.json").read_text())["per_identity"]
SKIP = {"service-role-eks"}
NJ = -0.5                                                                 # pseudo row 'not judged' in (b), below zero on the linear part
# drawn in this order: the ring of b = 1 first, then the shared-rate square, then the b = 1/7 dot on top
S = [("b1", dict(marker="o", ms=5.4, mfc="none", mec=BLUE, mew=0.8, ls="none", zorder=3)),
     ("uniform", dict(marker="s", ms=3.0, mfc=DGREY, mec="white", mew=0.3, ls="none", zorder=4)),
     ("b1/7", dict(marker="o", ms=2.2, mfc=BLUE, mec="white", mew=0.4, ls="none", zorder=5))]
plt.rcParams.update({"xtick.labelsize": 6.5, "ytick.labelsize": 6.5})

fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.05), sharex=True)
fig.subplots_adjust(left=0.235, right=0.975, top=0.905, bottom=0.115, hspace=0.12)
ax_a, ax_b = axes
for s, row in J.items():
    if s in SKIP or row["rho"] is None: continue
    x = row["rho"]
    if all(row[k] is None for k, _ in S): continue                        # judged by neither
    for k, kw in S:
        r = row[k]
        if r is None:
            if k == "uniform": ax_b.plot([x], [NJ], marker="x", ms=3.2, mew=0.8, color=DGREY, ls="none", zorder=4)
            continue
        if r["t1"] is not None: ax_a.plot([x], [r["t1"]], **kw)
        ax_b.plot([x], [r["per30_before"]], **kw)

for ax in axes:
    ax.set_xscale("log"); ax.set_xlim(0.2, 6e4); ax.grid(True, alpha=0.25, lw=0.5); spines(ax)
ax_a.set_ylim(-0.07, 1.25); ax_a.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax_a.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"])
ax_a.set_ylabel("foreign-target\ndetection")
ax_b.set_yscale("symlog", linthresh=1.0, linscale=0.9); ax_b.set_ylim(-0.8, 1200)
ax_b.set_yticks([NJ, 0, 0.5, 1, 10, 100, 1000]); ax_b.set_yticklabels(["not judged", "0", "0.5", "1", "10", "100", "1000"])
ax_b.yaxis.set_minor_locator(plt.NullLocator())
ax_b.axhline((NJ + 0) / 2, color="0.6", lw=0.5, zorder=1)                 # separates the pseudo row from the value axis
ax_b.set_ylabel("incidents per 30 days\n(before attribution)")
ax_b.set_xlabel("events per elapsed day of the identity (log)")
for b, lab in ((1.0 / 7.0, r"$b=1/7$"), (1.0, r"$b=1$")):
    ax_b.axhline(30 * b, color="0.15", lw=0.7, ls=(0, (4, 2)), zorder=1)
    ax_b.text(0.25, 30 * b * 1.18, lab, fontsize=6.5, color="0.15", va="bottom", ha="left")

# identities named in the text
def lab(ax, key, xy, xytext, ha="center", line=True):
    ax.annotate(pub(key), xy=xy, xytext=xytext, fontsize=6.5, color="0.25", ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", color="0.5", lw=0.5, shrinkA=1, shrinkB=2.5) if line else None)
sso, sec, app, ecs = (J[k] for k in ("service-role-sso", "secaudit-role-b", "app-platform-role", "service-role-ecs"))
lab(ax_a, "service-role-sso", (sso["rho"], sso["b1"]["t1"]), (sso["rho"] * 2.2, 0.16), ha="left")
lab(ax_a, "secaudit-role-b", (sec["rho"], sec["b1"]["t1"]), (sec["rho"] / 2.6, 0.29), ha="right")
lab(ax_a, "app-platform-role", (app["rho"], app["b1/7"]["t1"]), (app["rho"] / 2.4, 0.585), ha="right")
lab(ax_b, "app-platform-role", (app["rho"], app["uniform"]["per30_before"]), (1.6e3, 420))
lab(ax_b, "service-role-ecs", (ecs["rho"], ecs["uniform"]["per30_before"]), (1.5e2, 130))
fig.align_ylabels(axes)
tag(ax_a, "(a)"); tag(ax_b, "(b)")

hs = [Line2D([], [], **dict(S[1][1], label="one rate of 0.1% per event")), Line2D([], [], **dict(S[2][1], label=r"$b=1/7$")),
      Line2D([], [], **dict(S[0][1], label=r"$b=1$"))]
fig.legend(handles=hs, loc="upper center", ncol=3, fontsize=6.5, frameon=False, handlelength=1.0, handletextpad=0.4, columnspacing=1.4,
           bbox_to_anchor=(0.57, 1.0))
out = FIG / "ablate_uniform"
fig.savefig(out.with_suffix(".pdf")); fig.savefig(out.with_suffix(".png"), dpi=300); print("wrote", out)
