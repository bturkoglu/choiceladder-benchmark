"""Fig. 5: benchmark results in four panels, read from experiment/results/stage1_analysis.json and sup_analysis.json.
(a) Tier 2 accuracy of each open decision model against its comparators, (b) Tier 2 accuracy against median latency,
(c) Tier 1 accuracy with the supervised reference, (d) option-order flips. Run with dm-survey/.venv/bin/python figs/fig5_bench.py."""
import json, os
from matplotlib.lines import Line2D
from mplstyle import *
H = os.path.dirname(os.path.abspath(__file__)); E = f"{H}/../experiment/results"
O = json.load(open(f"{E}/stage1_analysis.json")); S = json.load(open(f"{E}/sup_analysis.json"))
t2 = lambda a: 100 * O["main"][a]["_mean"]["tier2_acc"]; t1 = lambda a: 100 * O["main"][a]["_mean"]["tier1_acc"]
ms = lambda a: 1000 * O["latency"][a]["median"]; flip = lambda a: 100 * O["flips"][a]["_mean"]
NAME = {"kev08": "Kev-0.8B", "decider2b": "Decider-2B", "kev4": "Kev-4B", "beveridge": "Beveridge-Large-C", "laya": "Laya",
        "jev114": "Jev", "geminidec1": "Gemini Decision 1", "gpt6luna": "OpenAI Decisions", "deberta_nli": "DeBERTa NLI"}
DM = ["kev08", "decider2b", "kev4", "beveridge", "laya"]; HOSTED = ["jev114", "geminidec1", "gpt6luna"]
SIZE = {"kev08": "08", "decider2b": "2", "kev4": "4"}
W, Ht = 7.16, 4.52
fig = plt.figure(figsize=(W, Ht))
def axes(x, y, w, h): return fig.add_axes([x / W, y / Ht, w / W, h / Ht])
def title(x, y, letter, text):
    fig.text(x / W, y / Ht, f"({letter})", fontsize=8, fontweight="bold", va="bottom", ha="left")
    fig.text((x + 0.2) / W, y / Ht, text, fontsize=7.4, va="bottom", ha="left")
# marker styles shared by (a) and (b)
M_DM = dict(marker="o", ms=5.6, mfc=BLUE, mec="white", mew=0.7, ls="none", zorder=6)
M_BASE = dict(marker="o", ms=4.6, mfc="white", mec=MUTED, mew=0.9, ls="none", zorder=4)
M_INST = dict(marker="o", ms=4.6, mfc=GREY_D, mec=GREY_D, mew=0.9, ls="none", zorder=4)
M_GEN = dict(marker="D", ms=6.2, mfc="none", mec=INK, mew=0.9, ls="none", zorder=5)
M_NLI = dict(marker="s", ms=4.4, mfc="white", mec=MUTED, mew=0.9, ls="none", zorder=4)
M_HOST = dict(marker="^", ms=5.2, mfc=INK, mec="white", mew=0.6, ls="none", zorder=6)

# ---------------- (a) each decision model against its comparators, Tier 2 ----------------
ax = axes(1.12, 2.94, 2.22, 1.24); title(0.02, 4.30, "a", "Tier 2 accuracy: decision model and its comparators")
ax.set_xlim(44, 66); ax.set_ylim(len(DM) - 0.45, -0.55); bare(ax); ax.set_yticks([])
ax.set_xticks([45, 50, 55, 60, 65]); ax.grid(axis="x", color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
ax.set_xlabel("accuracy on the four Tier 2 sets (%)", fontsize=6.6, color=MUTED, labelpad=2)
fig.text(3.47 / W, 4.14 / Ht, "\u0394 to primary comparator,\npoints [95% CI]", fontsize=6, color=MUTED, va="bottom", ha="left", linespacing=1.1)
for i, a in enumerate(DM):
    comp = O["primary"][a]["comparator"]; d, lo, hi = O["primary"][a]["tier2_diff"]; pts = [t2(a), t2(comp)]
    if a in SIZE:
        z = SIZE[a]; pts += [t2(f"qwen{z}inst"), t2(f"qwen{z}inst_gen")]
        ax.plot([t2(f"qwen{z}inst")], [i], **M_INST); ax.plot([t2(f"qwen{z}inst_gen")], [i], **M_GEN); ax.plot([t2(comp)], [i], **M_BASE)
    else:
        ax.plot([t2(comp)], [i], **M_NLI)
    ax.plot([min(pts), max(pts)], [i, i], color=GREY_M, lw=0.8, zorder=1, solid_capstyle="round")
    ax.plot([t2(comp), t2(a)], [i, i], color=BLUE, lw=2.0, zorder=3, solid_capstyle="round", alpha=0.55)
    ax.plot([t2(a)], [i], **M_DM)
    ax.text(43.3, i, NAME[a], ha="right", va="center", fontsize=6.8, clip_on=False)
    sign = "+" if d >= 0 else "−"; f = lambda v: f"{'−' if v < 0 else ''}{abs(v):.1f}"
    ax.text(66.9, i, f"{sign}{abs(d):.1f}", ha="left", va="center", fontsize=6.8, fontweight="bold", color=BLUE_D if lo > 0 else MUTED, clip_on=False)
    ax.text(69.9, i, f"[{f(lo)}, {f(hi)}]", ha="left", va="center", fontsize=6.2, color=MUTED, clip_on=False)
ax.text(62.3, 2.5, "ties with text generation", fontsize=5.9, color=INK, ha="right", va="center", fontstyle="italic")
ax.plot([62.5, t2("kev4") - 0.25], [2.47, 2.2], color=LINE, lw=0.5, zorder=2)
hs = [Line2D([], [], **M_DM), Line2D([], [], **M_GEN), Line2D([], [], **M_BASE), Line2D([], [], **M_NLI), Line2D([], [], **M_INST), Line2D([], [], **M_HOST)]
fig.legend(hs, ["open decision model", "instruct model, text generation", "base model, option scoring", "zero-shot NLI classifier", "instruct model, option scoring",
                "hosted decision service (latency is the API round trip)"],
           loc="lower left", bbox_to_anchor=(0.06 / W, 2.26 / Ht), ncol=3, fontsize=6.3, handletextpad=0.3, columnspacing=1.6, labelspacing=0.5, borderpad=0, handlelength=1.3)

# ---------------- (b) accuracy against latency ----------------
bx = axes(5.10, 2.94, 2.00, 1.24); title(4.70, 4.30, "b", "Tier 2 accuracy and time per decision")
bx.set_xscale("log"); bx.set_xlim(13, 640); bx.set_ylim(42, 70); bare(bx, ("bottom", "left"))
bx.set_xticks([20, 50, 100, 200, 400]); bx.set_xticklabels(["20", "50", "100", "200", "400"]); bx.minorticks_off()
bx.set_yticks([45, 50, 55, 60, 65, 70]); bx.grid(color=GRID, lw=0.5, zorder=0); bx.set_axisbelow(True)
bx.set_xlabel("median latency (ms, log scale)", fontsize=6.6, color=MUTED, labelpad=2); bx.set_ylabel("accuracy (%)", fontsize=6.6, color=MUTED, labelpad=2)
for z in ("08", "2", "4"):
    bx.plot([ms(f"qwen{z}base")], [t2(f"qwen{z}base")], **M_BASE); bx.plot([ms(f"qwen{z}inst")], [t2(f"qwen{z}inst")], **M_INST)
    bx.plot([ms(f"qwen{z}inst_gen")], [t2(f"qwen{z}inst_gen")], **M_GEN)
bx.plot([ms("deberta_nli")], [t2("deberta_nli")], **M_NLI)
for a in HOSTED: bx.plot([ms(a)], [t2(a)], **M_HOST)
for a in DM: bx.plot([ms(a)], [t2(a)], **M_DM)
LAB = {"decider2b": (0, -8, "center"), "kev08": (0, 8, "center"), "beveridge": (6, -5, "left"), "laya": (0, 8, "center"), "kev4": (-6, 5, "right"),
       "jev114": (-6, 2, "right"), "geminidec1": (6, 3, "left"), "gpt6luna": (7, -3, "left")}
for a, (dx, dy, ha) in LAB.items():
    bx.annotate(NAME[a].replace("Beveridge-Large-C", "Beveridge").replace("Gemini Decision 1", "Gemini").replace("OpenAI Decisions", "OpenAI"), (ms(a), t2(a)),
                xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=6.1, color=BLUE_D if a in DM else INK, fontweight="bold" if a in DM else "normal")
for z, lab, dx, dy, ha in [("08", "0.8B", -7, -1, "right"), ("2", "2B", -7, 0, "right"), ("4", "4B", -3, -9, "center")]:
    bx.annotate(lab, (ms(f"qwen{z}inst_gen"), t2(f"qwen{z}inst_gen")), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=5.9, color=MUTED)
bx.annotate("NLI", (ms("deberta_nli"), t2("deberta_nli")), xytext=(6, 0), textcoords="offset points", ha="left", va="center", fontsize=5.9, color=MUTED)
bx.annotate("option scoring", (105, 46.0), xytext=(0, -9), textcoords="offset points", ha="center", va="center", fontsize=5.9, color=MUTED)

# ---------------- (c) Tier 1 with the supervised reference ----------------
sup = 100 * S["summary"]["_tier1_mean"]["acc"]["mean"]; smin = 100 * S["summary"]["_tier1_mean"]["acc"]["min"]; smax = 100 * S["summary"]["_tier1_mean"]["acc"]["max"]
rows = [("ModernBERT, trained on each task", sup, AQUA)] + sorted(
    [(NAME[a], t1(a), BLUE) for a in DM] + [(NAME[a], t1(a), INK) for a in HOSTED] + [("Qwen3.5-4B, text generation", t1("qwen4inst_gen"), GREY_D)], key=lambda r: -r[1])
cx = axes(1.72, 0.40, 1.62, 1.44); title(0.02, 1.96, "c", "Tier 1 accuracy (popular benchmarks)")
cx.set_xlim(55, 85); cx.set_ylim(len(rows) - 0.4, -0.6); bare(cx); cx.set_yticks([]); cx.set_xticks([55, 65, 75, 85])
cx.grid(axis="x", color=GRID, lw=0.5, zorder=0); cx.set_axisbelow(True); cx.set_xlabel("mean accuracy on the four Tier 1 sets (%)", fontsize=6.6, color=MUTED, labelpad=2)
cx.plot([sup, sup], [-0.6, len(rows) - 0.4], color=AQUA, lw=0.7, ls=(0, (2.5, 2)), zorder=1)
for i, (lab, v, c) in enumerate(rows):
    cx.plot([55, v], [i, i], color=c, lw=1.1, alpha=0.35, zorder=2, solid_capstyle="butt")
    cx.plot([v], [i], marker="^" if c == INK else ("D" if c == GREY_D else "o"), ms=5.2, mfc="none" if c == GREY_D else c, mec=INK if c == GREY_D else "white", mew=0.9 if c == GREY_D else 0.7, ls="none", zorder=5)
    if c == AQUA: cx.plot([smin, smax], [i, i], color=AQUA_D, lw=1.4, zorder=4, solid_capstyle="butt")
    cx.text(54.2, i, lab, ha="right", va="center", fontsize=6.6, color=INK, fontweight="bold" if c == AQUA else "normal", clip_on=False)
    cx.text(86, i, f"{v:.1f}", ha="left", va="center", fontsize=6.4, color=AQUA_D if c == AQUA else INK, fontweight="bold" if c == AQUA else "normal", clip_on=False)

# ---------------- (d) option-order flips ----------------
q = [flip(f"qwen{z}{k}") for z in ("08", "2", "4") for k in ("base", "inst")]
rows = sorted([(NAME[a], flip(a), BLUE) for a in DM] + [(NAME[a], flip(a), INK) for a in HOSTED] + [("DeBERTa NLI classifier", flip("deberta_nli"), GREY_D)], key=lambda r: r[1])
dx_ = axes(5.10, 0.40, 1.72, 1.44); title(3.92, 1.96, "d", "Answers that change when the options are reordered")
dx_.set_xlim(0, 46); dx_.set_ylim(len(rows) + 0.6, -0.6); bare(dx_); dx_.set_yticks([]); dx_.set_xticks([0, 10, 20, 30, 40])
dx_.grid(axis="x", color=GRID, lw=0.5, zorder=0); dx_.set_axisbelow(True); dx_.set_xlabel("items whose answer changes (%), mean of eight sets", fontsize=6.6, color=MUTED, labelpad=2)
for i, (lab, v, c) in enumerate(rows):
    dx_.barh(i, max(v, 0.25), height=0.58, color=c, zorder=3, linewidth=0)
    dx_.text(-1.2, i, lab, ha="right", va="center", fontsize=6.6, clip_on=False)
    dx_.text(v + 1.0, i, f"{v:.0f}", ha="left", va="center", fontsize=6.4, color=INK)
i = len(rows)
dx_.barh(i, max(q) - min(q), left=min(q), height=0.58, color=GREY_M, zorder=3, linewidth=0)
dx_.plot(q, [i] * len(q), marker="|", ms=4.2, mec=MUTED, mew=0.8, ls="none", zorder=4)
dx_.text(-1.2, i, "Qwen3.5, option scoring (6)", ha="right", va="center", fontsize=6.6, clip_on=False)
dx_.text(min(q) - 1.0, i, f"{min(q):.0f}–{max(q):.0f}", ha="right", va="center", fontsize=6.4, color=INK)
save(fig, f"{H}/fig5_bench"); print("ok")
