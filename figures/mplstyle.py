"""Shared look for the matplotlib figures (fig3_timeline, fig4_evidence, fig5_bench). Colours follow tex/dmstyle.tex
and figs/figstyle.tex so that charts and TikZ diagrams read as one family."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

BLUE, BLUE_D, BLUE_L, BLUE_M = "#2A78D6", "#1B5AA8", "#EAF2FC", "#A9C8EE"
ORANGE, ORANGE_D, ORANGE_L = "#EB6834", "#B8481B", "#FDEEE6"
AQUA, AQUA_D, AQUA_L = "#1BAF7A", "#0F7D56", "#E2F5EE"
INK, MUTED, LINE = "#1B1B1A", "#5F5D57", "#8D8A83"
GREY_L, GREY_M, GREY_D, GRID = "#F4F2EE", "#DAD7D0", "#A8A59D", "#E8E6E0"
OUTCOME = {"better": BLUE, "mixed": GREY_M, "tied": GREY_D, "worse": ORANGE}

plt.rcParams.update({
    "font.family": "Helvetica Neue", "font.size": 7, "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.edgecolor": LINE, "axes.linewidth": 0.6, "axes.labelcolor": INK, "axes.labelsize": 7,
    "xtick.color": LINE, "ytick.color": LINE, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2.2, "ytick.major.size": 2.2, "text.color": INK, "legend.frameon": False,
    "hatch.linewidth": 0.5, "savefig.transparent": False,
})

def half_up(v, nd=0):
    """Round half up (26.5 -> 27), as a string; avoids Python's round-half-to-even."""
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(repr(round(float(v), 6))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))

def bare(ax, keep=("bottom",)):
    """Drop the axis box except the named spines."""
    for s in ("top", "right", "left", "bottom"): ax.spines[s].set_visible(s in keep)

def panel(ax, letter, title, x=0.0, y=1.0, dy=5):
    """Panel label '(a)' in bold followed by a regular-weight title, placed above the axes."""
    ax.annotate(f"({letter})", (x, y), xycoords="axes fraction", xytext=(0, dy), textcoords="offset points",
                fontsize=8, fontweight="bold", color=INK, va="bottom", ha="left")
    ax.annotate(title, (x, y), xycoords="axes fraction", xytext=(14, dy), textcoords="offset points",
                fontsize=7.4, color=INK, va="bottom", ha="left")

def save(fig, path):
    fig.savefig(path + ".pdf"); fig.savefig(path + ".png", dpi=220); plt.close(fig)
