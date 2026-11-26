#!/usr/bin/env python3
"""Fig. 7 (budget_curve): online operation per identity against the alert budget b.
Data: results/ladder/online4.json.
  (a) det["T1|Lu|<b>"][0]: foreign-target detection, mean over the 20 points in time
  (b) inc["Lu|<b>"]["per30"]: incidents per 30 days over the judged span, counted before attribution (as Table IV)
Built at the column width (3.5 in) and saved without a tight bounding box, so LaTeX does not rescale it.
Colour policy of the paper: app-platform-role BLUE circle, service-role-ecs dark grey square, secaudit-role-b gold triangle,
other identities light grey. service-role-sso is the weakest identity on foreign-target detection and is labelled in mid grey (diamond); service-role-ecs takes an open square.
service-role-eks (judged for less than a day at b <= 1) is omitted, as before.
2026-11-20: identity colours and markers, direct labels, 2b criterion line, y axis of (b) linear below 1 and logarithmic above."""
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import transforms
from chartstyle import RES, FIG, BLUE, ORDER, pub, spines, tag

DGREY, GOLD, LGREY = "#4d4d4d", "#9a7b1c", "0.75"
R = json.loads((RES / "ladder/online4.json").read_text())
B = ["0.03333333333333333", "0.14285714285714285", "0.3333333333333333", "1.0", "3.0", "10.0"]; X = [float(b) for b in B]
SKIP = {"service-role-eks"}                                    # judged for less than a day
# highlighted identities: raw key -> (line style, marker style). Lines are drawn in LINE_ORDER, markers in MARK_ORDER (last on top).
# service-role-ecs takes an open square drawn above app-platform-role, so that where the two coincide in (b) both stay visible.
HI = {"service-role-sso": (dict(color="0.55", lw=0.9), dict(marker="D", ms=2.8, mfc="0.55", mec="white", mew=0.3)),
      "secaudit-role-b": (dict(color=GOLD, lw=1.1), dict(marker="^", ms=3.6, mfc=GOLD, mec="white", mew=0.3)),
      "service-role-ecs": (dict(color=DGREY, lw=1.1), dict(marker="s", ms=3.4, mfc="none", mec=DGREY, mew=0.9)),
      "app-platform-role": (dict(color=BLUE, lw=1.1), dict(marker="o", ms=3.0, mfc=BLUE, mec="white", mew=0.3))}
LINE_ORDER = ["service-role-sso", "secaudit-role-b", "service-role-ecs", "app-platform-role"]
MARK_ORDER = ["service-role-sso", "secaudit-role-b", "app-platform-role", "service-role-ecs"]
plt.rcParams.update({"xtick.labelsize": 6.5, "ytick.labelsize": 6.5})

W, H = 3.5, 3.05
fig, axes = plt.subplots(2, 1, figsize=(W, H), sharex=True)
fig.subplots_adjust(left=0.165, right=0.735, top=0.985, bottom=0.115, hspace=0.12)
ax_a, ax_b = axes

def series(s):
    det = np.array([R[s]["det"].get(f"T1|Lu|{b}", [np.nan])[0] for b in B], float)
    inc = np.array([R[s]["inc"].get(f"Lu|{b}", {}).get("per30", np.nan) for b in B], float)
    return det, inc

others = [s for s in sorted(R, key=ORDER.get) if s not in SKIP and s not in HI]
for s in others:
    det, inc = series(s)
    if np.all(np.isnan(inc)): continue                                    # never judged
    kw = dict(color=LGREY, lw=0.6, marker="o", ms=1.5, mec="none", zorder=2)
    ax_a.plot(X, det, **kw); ax_b.plot(X, inc, **kw)
for z, s in enumerate(LINE_ORDER):
    det, inc = series(s)
    for ax, y in ((ax_a, det), (ax_b, inc)): ax.plot(X, y, **HI[s][0], zorder=4 + z)
for z, s in enumerate(MARK_ORDER):
    det, inc = series(s)
    for ax, y in ((ax_a, det), (ax_b, inc)): ax.plot(X, y, ls="none", **HI[s][1], zorder=10 + z)

# budget criterion lines in (b): b and 2b alerts per identity-day, over 30 days
xx = np.array([X[0], X[-1]])
for k, ls in ((1, (0, (4, 2))), (2, (0, (1.2, 1.4)))):
    ax_b.plot(xx, 30 * k * xx, color="0.15", lw=0.8, ls=ls, zorder=3)

for ax in axes:
    ax.set_xscale("log"); ax.set_xticks(X); ax.set_xticklabels(["1/30", "1/7", "1/3", "1", "3", "10"]); ax.minorticks_off()
    ax.set_xlim(X[0] / 1.25, X[-1] * 1.25); ax.grid(True, alpha=0.25, lw=0.5); spines(ax)
ax_a.set_ylim(-0.06, 1.17); ax_a.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax_a.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"])
ax_a.set_ylabel("foreign-target\ndetection")
ax_b.set_yscale("symlog", linthresh=1.0, linscale=0.9); ax_b.set_ylim(-0.1, 1200)
ax_b.set_yticks([0, 0.5, 1, 10, 100, 1000]); ax_b.set_yticklabels(["0", "0.5", "1", "10", "100", "1000"])
ax_b.yaxis.set_minor_locator(plt.NullLocator())
ax_b.set_ylabel("incidents per 30 days\n(before attribution)")
ax_b.set_xlabel(r"alert budget $b$ per identity-day (log)")
fig.align_ylabels(axes)
tag(ax_a, "(a)"); tag(ax_b, "(b)")

# direct labels in the right margin, joined to the last point of each line
def end_labels(ax, items, x_text=1.05):
    """items: (text, y_data_of_last_point, y_text_in_data, colour)."""
    tr = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for txt, y0, y1, c in items:
        ax.annotate(txt, xy=(X[-1] * 1.12, y0), xycoords="data", xytext=(x_text, y1), textcoords=tr, fontsize=6.5, color=c,
                    va="center", ha="left", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.5, shrinkA=0.5, shrinkB=0.5))
last = {s: series(s) for s in HI}
end_labels(ax_a, [(pub("service-role-ecs"), last["service-role-ecs"][0][-1], 1.04, DGREY),
                  (pub("app-platform-role"), last["app-platform-role"][0][-1], 0.89, BLUE),
                  (pub("secaudit-role-b"), last["secaudit-role-b"][0][-1], 0.74, GOLD),
                  (pub("service-role-sso"), last["service-role-sso"][0][-1], 0.25, "0.35")])
for k in (1, 2):                                                          # criterion lines labelled at their right end
    ax_b.text(1.03, 30 * k * X[-1], r"$b$" if k == 1 else r"$2b$", transform=transforms.blended_transform_factory(ax_b.transAxes, ax_b.transData),
              fontsize=6.5, color="0.15", va="center", ha="left", clip_on=False)

out = FIG / "budget_curve"
fig.savefig(out.with_suffix(".pdf")); fig.savefig(out.with_suffix(".png"), dpi=300); print("wrote", out)
