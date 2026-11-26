"""Shared chart style of the figures."""
import json, re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; RES = HERE.parent / "results"; FIG = HERE / "out"; FIG.mkdir(exist_ok=True)   # release layout
plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.3, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"], "mathtext.fontset": "stix"})
BLUE, ORANGE, PURPLE, RED, GREY = "#3b6ea5", "#d98c2b", "#7e57c2", "#c0392b", "0.45"
GCOL = {"act": "#2a9d8f", "tgt": "#6a994e", "val": "#e07a1f"}
def pub(s): return s   # release: the result files already carry the public names
import sys; sys.path.insert(0, str(HERE.parent)); import idorder
ORDER = idorder.RANK    # identities in the order of the original names, so that ties and overlapping lines draw as in the paper
def spines(ax):
    for sp in ax.spines.values(): sp.set_color("0.5")
def tag(ax, s, x=0.015, y=0.93):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=6.8, fontweight="bold", va="top", ha="left", color="0.1")
def note(ax, s, x=0.985, y=0.93, ha="right"):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=6.0, va="top", ha=ha, color="0.32", style="italic")
def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.01); fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.01); print("wrote", name)
