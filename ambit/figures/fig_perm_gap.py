#!/usr/bin/env python3
"""Fig. S1 (perm_gap): granted and used actions per identity, from the provider's action-level access records.
usage: fig_perm_gap.py"""
import collections
import numpy as np
from matplotlib.lines import Line2D
from chartstyle import *

plt.rcParams["legend.fontsize"] = 6.5            # chartstyle sets 6.3, below the 6.5 pt floor
DGREY = "#4d4d4d"                                 # service-linked roles (colour policy)
ZERO_X = 0.5                                      # pseudo tick "0" on the log axis for an identity with no recorded use
MARK_TRUNCATED = True                             # dagger on identities whose provider listing is cut (see TRUNC below)
STUDY = ["admin-sso-role", "secaudit-role-b", "secaudit-role", "secaudit-admin", "service-role-eks", "service-role-rds", "service-role-ecs", "marketplace-lambda-role", "backend-codedeploy-role",
         "marketplace-resolve-role-1", "marketplace-resolve-role-test", "apigw-logs-role", "service-role-elb", "service-role-autoscaling", "app-platform-role", "monitoring-role-rds", "ecs-task-exec-role", "service-role-devopsguru"]


def load():
    R = collections.defaultdict(lambda: [0, 0]); S = collections.defaultdict(list)
    # act_gap_paged.txt follows the marker of the account API to the end of every listing.
    for l in open(RES / "iam_gap/act_gap_paged.txt"):
        n, s, g, u, la = l.rstrip("\n").split("|"); R[n][0] += int(g); R[n][1] += int(u); S[n].append(s)
    # A listing runs over the service namespaces in alphabetical order. Every listing of 200 or more namespaces that is complete ends at
    # 'xray' (e.g. secaudit-role-b, 336 namespaces). The administrator roles stop at 'kafka' after 232 namespaces, so their listing is cut
    # and their granted and used counts are lower bounds.
    trunc = {n for n in STUDY if len(S[n]) >= 200 and S[n][-1] != "xray"}
    return R, trunc


def pdf_width(fig):
    import io, re
    buf = io.BytesIO(); fig.savefig(buf, format="pdf", bbox_inches="tight", pad_inches=0.01)
    m = re.search(rb"/MediaBox \[\s*([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", buf.getvalue()); return (float(m[3]) - float(m[1])) / 72.0


def fit_width(fig, W=3.5):
    """Move the left and right subplot edges until the PDF that save() writes is W inches wide, so that the printed size equals the set size."""
    fig.canvas.draw(); bb = fig.get_tightbbox(fig.canvas.get_renderer()); sp = fig.subplotpars
    fig.subplots_adjust(left=sp.left - (bb.x0 - 0.01) / W, right=sp.right + (W - 0.01 - bb.x1) / W)
    for _ in range(6):
        d = W - pdf_width(fig)
        if abs(d) < 0.002: break
        sp = fig.subplotpars; fig.subplots_adjust(right=sp.right + d / W)


def unused_txt(g, u):
    p = 100.0 * (1.0 - u / g)
    if u > 0 and p >= 99.5: return ">99"
    return f"{p:.0f}"


def main():
    R, TRUNC = load()
    rows = sorted([(n, R[n][0], R[n][1], n.startswith("service-role-")) for n in STUDY], key=lambda x: (x[1], -x[2]))
    fig, ax = plt.subplots(figsize=(3.5, 3.1)); y = np.arange(len(rows))
    COLX = 1.105                                                  # right edge of the "% unused" column, axes coordinates
    for i, (n, g, u, slr) in enumerate(rows):
        c = DGREY if slr else BLUE; m = "s" if slr else "o"; xu = u if u > 0 else ZERO_X
        ax.plot([xu, g], [i, i], color="0.78", lw=1.0, zorder=1, solid_capstyle="butt")
        # granted ring drawn larger than the used dot, so that it stays visible around the dot when used = granted
        ax.scatter([g], [i], s=30, facecolor="white", edgecolor="0.3", lw=0.8, zorder=2)
        if u > 0: ax.scatter([u], [i], s=11 if slr else 12, color=c, marker=m, lw=0, zorder=3)
        else: ax.scatter([ZERO_X], [i], s=18, color=c, marker="x", lw=1.0, zorder=3)
        ax.text(COLX, i, unused_txt(g, u), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=6.5, color="0.15")
    ax.text(COLX, len(rows) - 0.4, "% unused", transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontsize=6.5, color="0.15")
    labels = [pub(r[0]) + ("$^{\\dagger}$" if MARK_TRUNCATED and r[0] in TRUNC else "") for r in rows]
    ax.set_xscale("log"); ax.set_ylim(-0.6, len(rows) - 0.4)
    has_zero = any(u == 0 for _, _, u, _ in rows)                  # the full listing of 2026-11-20 leaves no identity without recorded use
    if has_zero:
        ax.set_xlim(0.36, 14000)
        ax.set_xticks([ZERO_X, 1, 10, 100, 1000, 10000]); ax.set_xticklabels(["0", "$10^0$", "$10^1$", "$10^2$", "$10^3$", "$10^4$"])
    else:
        ax.set_xlim(0.8, 14000); ax.set_xticks([1, 10, 100, 1000, 10000]); ax.set_xticklabels(["$10^0$", "$10^1$", "$10^2$", "$10^3$", "$10^4$"])
    ax.xaxis.set_minor_locator(plt.matplotlib.ticker.LogLocator(base=10, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax.set_xticks([t for t in ax.get_xticks(minor=True) if t >= 0.95], minor=True)
    if has_zero:                                                    # break marks on the bottom spine between the pseudo tick 0 and 10^0
        for xb in (0.66, 0.72):
            ax.plot([xb / 1.04, xb * 1.04], [-0.02, 0.02], transform=ax.get_xaxis_transform(), color="0.5", lw=0.7, clip_on=False, zorder=5)
        ax.plot([0.66, 0.72], [0, 0], transform=ax.get_xaxis_transform(), color="white", lw=1.6, clip_on=False, zorder=4)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=6.5); ax.tick_params(axis="y", length=0, pad=2)
    ax.set_xlabel("actions (log)", labelpad=1); ax.grid(True, axis="x", alpha=0.25, lw=0.5); ax.get_xgridlines()[0].set_visible(False)
    H = [Line2D([], [], ls="", marker="o", mfc="white", mec="0.3", mew=0.8, ms=5.2, label="granted"),
         Line2D([], [], ls="", marker="o", color=BLUE, ms=3.8, label="used, customer-managed"),
         Line2D([], [], ls="", marker="s", color=DGREY, ms=3.4, label="used, service-linked")]
    if has_zero: H.insert(2, Line2D([], [], ls="", marker="x", color=BLUE, mew=1.0, ms=4, label="no recorded use, drawn at 0"))
    fig.legend(handles=H, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, handletextpad=0.2, columnspacing=1.0, borderaxespad=0.1, labelspacing=0.35)
    spines(ax); fig.subplots_adjust(left=0.375, right=0.885, bottom=0.095, top=0.88); fit_width(fig); save(fig, "perm_gap")
    g = sum(R[n][0] for n in STUDY); u = sum(R[n][1] for n in STUDY); un = [1 - R[n][1] / R[n][0] for n in STUDY]
    sl = [1 - R[n][1] / R[n][0] for n in STUDY if n.startswith("service-role-")]
    print(f"granted {g} used {u} median unused {100 * np.median(un):.1f}% service-linked {100 * min(sl):.1f}-{100 * max(sl):.1f}% truncated listings: {sorted(pub(n) for n in TRUNC)}")
    gx = sum(R[n][0] for n in STUDY if n not in TRUNC); ux = sum(R[n][1] for n in STUDY if n not in TRUNC)
    print(f"without the truncated listings: {ux} of {gx} granted actions used")


if __name__ == "__main__":
    main()
