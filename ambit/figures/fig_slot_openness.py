#!/usr/bin/env python3
"""Fig. 3 (slot_openness): openness of the slots of the 22 identities.
Openness is p_new(s) = (D_s + 1/2) / (N_s + 1) everywhere (Equation eq:pnew), the quantity M2 scores with.
usage: fig_slot_openness.py"""
import json
import numpy as np
from matplotlib.lines import Line2D
from chartstyle import *

plt.rcParams["legend.fontsize"] = 6.5
FD = RES / "figdata"
NMIN = 100                                        # panel (b) and the quoted shares use the slots with at least this many observations
CUTS = (0.01, 0.1)                                # reference lines of panel (b), the cut-offs the text quotes
LINES_A = (0.5, 0.1, 0.01)                        # lines of constant p_new drawn in panel (a)
GNAME = {"act": "action", "tgt": "target", "val": "value"}
GLS = {"act": (0, (1, 1.2)), "tgt": (0, (3.2, 1.6)), "val": "-"}      # colour policy: action dotted, target dashed, value solid
GMK = {"act": "^", "tgt": "s", "val": "o"}                          # and action triangle, target square, value circle
ALLC = "0.15"
W = 3.5


def pdf_width(fig):
    import io, re
    buf = io.BytesIO(); fig.savefig(buf, format="pdf", bbox_inches="tight", pad_inches=0.01)
    m = re.search(rb"/MediaBox \[\s*([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", buf.getvalue()); return (float(m[3]) - float(m[1])) / 72.0


def pnew(N, D): return (D + 0.5) / (N + 1.0)


def load():
    P = []
    for f in sorted(FD.glob("slots_*.json"), key=lambda f: ORDER[f.stem[len("slots_"):]]):
        s = f.stem[len("slots_"):]
        for g, N, Dn, lvl in json.loads(f.read_text()): P.append((s, g, N, Dn, lvl))
    return P


def ecdf(v):
    v = np.sort(v); return np.r_[v[0], v], np.r_[0.0, np.arange(1, len(v) + 1) / len(v)]


def at(v, x): return float(np.mean(np.asarray(v) <= x))


def build(P, right=0.985):
    fig = plt.figure(figsize=(W, 2.2))
    a = fig.add_axes([0.13, 0.17, 0.36, 0.66]); b = fig.add_axes([0.625, 0.17, right - 0.625, 0.66])
    # (a) observations against distinct identifiers, one point per slot, kept as vector marks
    for g in ("val", "tgt", "act"):
        x = np.array([p[2] for p in P if p[1] == g], float); y = np.array([p[3] for p in P if p[1] == g], float)
        a.scatter(x, y, s=5.5 if g != "act" else 7, marker=GMK[g], facecolor=GCOL[g], edgecolor="none", alpha=0.55, zorder=3 if g == "act" else 2)
    xx = np.logspace(0, 7.4, 400)
    for pn in LINES_A:
        yy = pn * (xx + 1.0) - 0.5; k = yy >= 1.0                   # D_s >= 1 for every slot, so the line starts where it reaches D_s = 1
        a.plot(xx[k], yy[k], color="0.25", lw=0.6, ls=(0, (3, 2)), zorder=4)
    a.axvline(NMIN, color="0.55", lw=0.6, ls=(0, (1, 1.5)), zorder=1)
    a.set_xscale("log"); a.set_yscale("log"); a.set_xlim(0.7, 2.5e7); a.set_ylim(0.7, 6e5)
    for pn, yl in zip(LINES_A, (1.2e5, 7e4, 3.5e4)):           # label each line above the point cloud, along the line
        xl = (yl + 0.5) / pn - 1.0; p0 = a.transData.transform((xl, yl)); p1 = a.transData.transform((xl * 2, pn * (xl * 2 + 1) - 0.5))
        angle = np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0]))
        a.text(xl, yl, f"{pn:g}", fontsize=6.5, color="0.15", rotation=angle, rotation_mode="anchor", ha="center", va="center", zorder=5,
               bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"))           # inline label that breaks its own line
    a.set_xlabel(r"observations $N_s$ (log)", labelpad=1); a.set_ylabel(r"distinct identifiers $D_s$ (log)", labelpad=1)
    a.set_xticks([1, 1e2, 1e4, 1e6]); a.set_yticks([1, 1e1, 1e2, 1e3, 1e4, 1e5])
    for ax_ in (a.xaxis, a.yaxis): ax_.set_minor_locator(plt.matplotlib.ticker.LogLocator(base=10, subs=(1.0,), numticks=20)); ax_.set_minor_formatter(plt.NullFormatter())
    a.grid(True, alpha=0.25, lw=0.5); spines(a); tag(a, "(a)")
    # (b) cumulative distribution of p_new over the slots with N_s >= NMIN, per group and over all groups
    Q = [p for p in P if p[2] >= NMIN]; allv = np.array([pnew(p[2], p[3]) for p in Q])
    xs, ys = ecdf(allv)
    b.plot(xs, ys, color="0.8", lw=3.2, drawstyle="steps-post", solid_capstyle="butt", zorder=2)
    mk_x = {g: (10 ** -4.0, 10 ** -2.6) for g in ("act", "tgt", "val")}   # marker positions on the rising part, where the groups are apart
    for g in ("act", "tgt", "val"):
        v = np.array([pnew(p[2], p[3]) for p in Q if p[1] == g]); xg, yg = ecdf(v)
        b.plot(xg, yg, color=GCOL[g], lw=1.0, ls=GLS[g], drawstyle="steps-post", zorder=3)
        mx = np.array(mk_x[g]); my = [at(v, t) for t in mx]
        b.scatter(mx, my, marker=GMK[g], s=13, color=GCOL[g], edgecolor="white", lw=0.4, zorder=4)
    for c in CUTS: b.axvline(c, color="0.3", lw=0.6, ls=(0, (3, 2)), zorder=1)
    s1 = at(allv, CUTS[0]); s2 = 1.0 - at(allv, CUTS[1])
    b.scatter([CUTS[0], CUTS[1]], [s1, 1 - s2], s=10, color=ALLC, zorder=5, lw=0)
    b.plot([1e-7, CUTS[0]], [s1, s1], color=ALLC, lw=0.6, ls=(0, (1, 1.5)), zorder=1)
    b.text(2.2e-7, s1 + 0.02, f"{100 * s1:.0f}% at or\nbelow 0.01", fontsize=6.5, color=ALLC, ha="left", va="bottom", linespacing=1.0)
    b.text(CUTS[1] * 1.25, 0.5, f"{100 * s2:.1f}% above 0.1", fontsize=6.5, color=ALLC, ha="left", va="center", rotation=90)
    for c in CUTS: b.text(c, 1.02, f"{c:g}", fontsize=6.5, color="0.2", ha="center", va="bottom", transform=b.get_xaxis_transform())
    b.set_xscale("log"); b.set_xlim(1e-7, 1.5); b.set_ylim(0, 1.0); b.set_xticks([1e-6, 1e-4, 1e-2, 1])
    b.xaxis.set_minor_locator(plt.matplotlib.ticker.LogLocator(base=10, subs=(1.0,), numticks=20)); b.xaxis.set_minor_formatter(plt.NullFormatter())
    b.set_yticks([0, 0.25, 0.5, 0.75, 1]); b.set_yticklabels(["0", "0.25", "0.5", "0.75", "1"])
    b.set_xlabel(r"$p_{\mathrm{new}}(s)$ (log)", labelpad=1); b.set_ylabel(r"share of slots, $N_s\geq 100$", labelpad=1)
    b.grid(True, alpha=0.25, lw=0.5); spines(b); tag(b, "(b)")
    H = [Line2D([], [], color=GCOL[g], ls=GLS[g], lw=1.0, marker=GMK[g], ms=3.6, mec="white", mew=0.3, label=GNAME[g]) for g in ("act", "tgt", "val")]
    H.append(Line2D([], [], color="0.8", lw=3.2, label="all slots"))
    fig.legend(handles=H, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, handlelength=2.2, handletextpad=0.5, columnspacing=1.1, borderaxespad=0.1)
    return fig, Q, allv


def main():
    P = load(); fig, Q, allv = build(P)
    d = W - pdf_width(fig)
    if abs(d) > 0.002: plt.close(fig); fig, Q, allv = build(P, right=0.985 + d / W)
    save(fig, "slot_openness")
    n = len(Q); dn = np.array([p[3] / p[2] for p in Q]); grp = np.array([p[1] for p in Q])
    print(f"slots {len(P)}, with N>={NMIN}: {n}")
    print(f"p_new<=0.01: {np.sum(allv <= 0.01)} ({100 * np.mean(allv <= 0.01):.1f}%), p_new>0.1: {np.sum(allv > 0.1)} ({100 * np.mean(allv > 0.1):.2f}%), "
          f"p_new>0.5: {np.sum(allv > 0.5)} of which values {np.sum((allv > 0.5) & (grp == 'val'))}, targets {np.sum((allv > 0.5) & (grp == 'tgt'))}")
    print(f"D/N<=0.01: {np.sum(dn <= 0.01)} ({100 * np.mean(dn <= 0.01):.1f}%), D/N>0.1: {np.sum(dn > 0.1)} ({100 * np.mean(dn > 0.1):.2f}%), D/N>0.5: {np.sum(dn > 0.5)}")
    for g in ("act", "tgt", "val"):
        v = allv[grp == g]; print(f"  {GNAME[g]:6s} n={len(v)} <=0.01 {100 * np.mean(v <= 0.01):.1f}%  >0.1 {100 * np.mean(v > 0.1):.1f}%  >0.5 {np.sum(v > 0.5)}")


if __name__ == "__main__":
    main()
