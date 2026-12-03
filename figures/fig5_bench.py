"""Fig. 5: benchmark results in five panels, read from experiment/results/stage1_analysis.json and sup_analysis.json.
Top row: (a) Tier 2 accuracy of each open decision model against its comparators, with the difference to the primary
comparator and to same-size text generation; (b) Tier 2 accuracy against median latency, hosted services in their own band.
Bottom row: (c) Tier 1 accuracy with the supervised reference, (d) calibration error on Tier 2 as shipped and after
temperature scaling, (e) option-order flips. Run with dm-survey/.venv/bin/python figs/fig5_bench.py."""
import json, os
from matplotlib.lines import Line2D
from mplstyle import *
H = os.path.dirname(os.path.abspath(__file__)); E = f"{H}/../experiment/results"
O = json.load(open(f"{E}/stage1_analysis.json")); S = json.load(open(f"{E}/sup_analysis.json"))
t2 = lambda a: 100 * O["main"][a]["_mean"]["tier2_acc"]; t1 = lambda a: 100 * O["main"][a]["_mean"]["tier1_acc"]
ms = lambda a: 1000 * O["latency"][a]["median"]; flip = lambda a: 100 * O["flips"][a]["_mean"]
NAME = {"kev08": "Kev-0.8B", "decider2b": "Decider-2B", "kev4": "Kev-4B", "beveridge": "Beveridge-Large-C", "laya": "Laya",
        "jev114": "Jev", "geminidec1": "Gemini Decision 1", "gpt6luna": "OpenAI Decisions", "deberta_nli": "DeBERTa NLI"}
SHORT = {"beveridge": "Beveridge", "geminidec1": "Gemini", "gpt6luna": "OpenAI"}
DM = ["kev08", "decider2b", "kev4", "beveridge", "laya"]; HOSTED = ["jev114", "geminidec1", "gpt6luna"]
SIZE = {"kev08": "08", "decider2b": "2", "kev4": "4"}
QWEN = [(f"qwen{z}{k}", f"{lab} {kn}") for z, lab in (("08", "0.8B"), ("2", "2B"), ("4", "4B")) for k, kn in (("base", "base"), ("inst", "instruct"))]
FS = 6.6                                                       # smallest text in the figure is 6.5 pt
W, Ht = 7.16, 5.14
fig = plt.figure(figsize=(W, Ht))
def axes(x, y, w, h): return fig.add_axes([x / W, y / Ht, w / W, h / Ht])
def title(x, y, letter, text):
    fig.text(x / W, y / Ht, f"({letter})", fontsize=8, fontweight="bold", va="bottom", ha="left")
    fig.text((x + 0.2) / W, y / Ht, text, fontsize=7.4, va="bottom", ha="left")
def num(v, nd=1): return ("−" if float(half_up(v, nd)) < 0 else "") + half_up(abs(v), nd)   # proper minus sign, rounded half up
# marker styles shared by (a) and (b)
M_DM = dict(marker="o", ms=5.6, mfc=BLUE, mec="white", mew=0.7, ls="none", zorder=6)
M_BASE = dict(marker="o", ms=4.6, mfc="white", mec=MUTED, mew=0.9, ls="none", zorder=4)
M_INST = dict(marker="o", ms=4.6, mfc=GREY_D, mec=GREY_D, mew=0.9, ls="none", zorder=4)
M_GEN = dict(marker="D", ms=6.2, mfc="none", mec=INK, mew=0.9, ls="none", zorder=5)
M_NLI = dict(marker="s", ms=4.4, mfc="white", mec=MUTED, mew=0.9, ls="none", zorder=4)
M_HOST = dict(marker="^", ms=5.2, mfc=INK, mec="white", mew=0.6, ls="none", zorder=6)
TOP, TH = 3.72, 1.14                                           # top row: axes bottom and height (inches)
BOT, BH = 0.52, 1.98                                           # bottom row

# ---------------- (a) each decision model against its comparators, Tier 2 ----------------
ax = axes(1.02, TOP, 1.70, TH); title(0.02, TOP + TH + 0.12, "a", "Tier 2 accuracy: decision model and its comparators")
ax.set_xlim(44, 66); ax.set_ylim(len(DM) - 0.45, -0.55); bare(ax); ax.set_yticks([])
ax.set_xticks([45, 50, 55, 60, 65]); ax.grid(axis="x", color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
ax.set_xlabel("accuracy on the four Tier 2 sets (%)", fontsize=FS, color=MUTED, labelpad=2)
C1, C2 = 2.80, 3.74                                            # the two difference columns (inches)
fig.text(C1 / W, (TOP + TH + 0.03) / Ht, "Δ to primary\ncomparator", fontsize=6.5, color=MUTED, va="bottom", ha="left", linespacing=1.1)
fig.text(C2 / W, (TOP + TH + 0.03) / Ht, "Δ to same-size\ntext generation", fontsize=6.5, color=MUTED, va="bottom", ha="left", linespacing=1.1)
fig.text(C1 / W, (TOP - 0.265) / Ht, "accuracy points [95% CI]", fontsize=6.5, color=MUTED, va="center", ha="left")
def delta(xin, i, v):
    y = (TOP + TH * (1 - (i + 0.55) / len(DM))) / Ht
    if v is None: fig.text((xin + 0.10) / W, y, "–", fontsize=6.8, color=MUTED, va="center", ha="left"); return
    d, lo, hi = v
    fig.text(xin / W, y, ("+" if float(half_up(d, 1)) > 0 else "") + num(d), fontsize=6.8, fontweight="bold", color=BLUE_D if lo > 0 else MUTED, va="center", ha="left")
    fig.text((xin + 0.30) / W, y, f"[{num(lo)}, {num(hi)}]", fontsize=6.5, color=MUTED, va="center", ha="left")
for i, a in enumerate(DM):
    comp = O["primary"][a]["comparator"]; pts = [t2(a), t2(comp)]
    if a in SIZE:
        z = SIZE[a]; pts += [t2(f"qwen{z}inst"), t2(f"qwen{z}inst_gen")]
        ax.plot([t2(f"qwen{z}inst")], [i], **M_INST); ax.plot([t2(f"qwen{z}inst_gen")], [i], **M_GEN); ax.plot([t2(comp)], [i], **M_BASE)
    else:
        ax.plot([t2(comp)], [i], **M_NLI)
    ax.plot([min(pts), max(pts)], [i, i], color=GREY_M, lw=0.8, zorder=1, solid_capstyle="round")
    ax.plot([t2(comp), t2(a)], [i, i], color=BLUE, lw=2.0, zorder=3, solid_capstyle="round", alpha=0.55)
    ax.plot([t2(a)], [i], **M_DM)
    ax.text(43.5, i, NAME[a], ha="right", va="center", fontsize=6.8, clip_on=False)
    delta(C1, i, O["primary"][a]["tier2_diff"])
    delta(C2, i, O["secondary"][a]["vs_instruct_generation"] if a in SIZE else None)
hs = [Line2D([], [], **M_DM), Line2D([], [], **M_GEN), Line2D([], [], **M_BASE), Line2D([], [], **M_NLI), Line2D([], [], **M_INST), Line2D([], [], **M_HOST)]
fig.legend(hs, ["open decision model", "instruct model, text generation", "base model, option scoring", "zero-shot NLI classifier", "instruct model, option scoring",
                "hosted decision service"],
           loc="lower left", bbox_to_anchor=(0.06 / W, 3.02 / Ht), ncol=3, fontsize=6.6, handletextpad=0.3, columnspacing=2.2, labelspacing=0.5, borderpad=0, handlelength=1.3)

# ---------------- (b) accuracy against latency: local models, and hosted services in their own band ----------------
title(4.66, TOP + TH + 0.12, "b", "Tier 2 accuracy and time per decision")
bx = axes(5.00, TOP, 1.32, TH)
bx.set_xscale("log"); bx.set_xlim(13, 430); bx.set_ylim(42, 70); bare(bx, ("bottom", "left"))
bx.set_xticks([20, 50, 100, 200, 400]); bx.set_xticklabels(["20", "50", "100", "200", "400"]); bx.minorticks_off()
bx.set_yticks([45, 50, 55, 60, 65, 70]); bx.grid(color=GRID, lw=0.5, zorder=0); bx.set_axisbelow(True)
bx.set_xlabel("latency on a local GPU (ms)", fontsize=FS, color=MUTED, labelpad=2); bx.set_ylabel("accuracy (%)", fontsize=FS, color=MUTED, labelpad=2)
for z in ("08", "2", "4"):
    bx.plot([ms(f"qwen{z}base")], [t2(f"qwen{z}base")], **M_BASE); bx.plot([ms(f"qwen{z}inst")], [t2(f"qwen{z}inst")], **M_INST)
    bx.plot([ms(f"qwen{z}inst_gen")], [t2(f"qwen{z}inst_gen")], **M_GEN)
bx.plot([ms("deberta_nli")], [t2("deberta_nli")], **M_NLI)
for a in DM: bx.plot([ms(a)], [t2(a)], **M_DM)
lab = lambda axx, a, txt, dx, dy, ha, **kw: axx.annotate(txt, (ms(a), t2(a)), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                                                         fontsize=6.5, **kw)
dmk = dict(color=BLUE_D, fontweight="bold")
lab(bx, "decider2b", "Decider-2B", -4, 17, "left", **dmk); bx.annotate("", (ms("decider2b"), t2("decider2b") + 0.9), xytext=(ms("decider2b"), t2("decider2b") + 4.0),
                                                                       arrowprops=dict(arrowstyle="-", color=BLUE_D, lw=0.5))
lab(bx, "kev08", "Kev-0.8B", 5, 0.5, "left", **dmk); lab(bx, "beveridge", "Beveridge", 5, -1, "left", **dmk); lab(bx, "laya", "Laya", 5, 0, "left", **dmk)
lab(bx, "kev4", "Kev-4B", 0, 8, "center", **dmk)
lab(bx, "qwen08inst_gen", "0.8B", -1, -8.5, "center", color=MUTED); lab(bx, "qwen2inst_gen", "2B", -6, 0, "right", color=MUTED); lab(bx, "qwen4inst_gen", "4B", -6, 0, "right", color=MUTED)
lab(bx, "deberta_nli", "NLI", 5, 1.5, "left", color=MUTED)
bx.text(108, 43.6, "Qwen3.5, option scoring", ha="center", va="center", fontsize=6.5, color=MUTED)
hx = axes(6.38, TOP, 0.74, TH)                                 # hosted services: API round trip, a different quantity
hx.set_xscale("log"); hx.set_xlim(165, 420); hx.set_ylim(42, 70); bare(hx, ("bottom",)); hx.set_facecolor(GREY_L)
hx.set_xticks([200, 300]); hx.set_xticklabels(["200", "300"]); hx.minorticks_off(); hx.set_yticks([45, 50, 55, 60, 65, 70]); hx.tick_params(axis="y", length=0, labelleft=False)
hx.grid(axis="y", color="white", lw=0.6, zorder=0); hx.set_axisbelow(True); hx.set_xlabel("round trip (ms)", fontsize=FS, color=MUTED, labelpad=2)
for a in HOSTED: hx.plot([ms(a)], [t2(a)], **M_HOST)
lab(hx, "jev114", "Jev", -1, -8, "center", color=INK); lab(hx, "geminidec1", "Gemini", 3, 8, "center", color=INK); lab(hx, "gpt6luna", "OpenAI", 0, -8, "center", color=INK)
hx.text(0.5, 0.045, "hosted services:\nAPI round trip,\nnot comparable", transform=hx.transAxes, ha="center", va="bottom", fontsize=6.5, fontstyle="italic", color=MUTED, linespacing=1.15)

# ---------------- (c) Tier 1 with the supervised reference ----------------
sup = 100 * S["summary"]["_tier1_mean"]["acc"]["mean"]; smin = 100 * S["summary"]["_tier1_mean"]["acc"]["min"]; smax = 100 * S["summary"]["_tier1_mean"]["acc"]["max"]
rows = [("Fine-tuned ModernBERT", sup, AQUA)] + sorted(
    [(NAME[a], t1(a), BLUE) for a in DM] + [(NAME[a], t1(a), INK) for a in HOSTED] + [("Qwen3.5-4B, generation", t1("qwen4inst_gen"), GREY_D)], key=lambda r: -r[1])
cx = axes(1.26, BOT, 0.78, BH); title(0.02, BOT + BH + 0.25, "c", "Tier 1 accuracy (popular benchmarks)")
cx.set_xlim(55, 85); cx.set_ylim(len(rows) - 0.4, -0.6); bare(cx); cx.set_yticks([]); cx.set_xticks([55, 65, 75, 85])
cx.grid(axis="x", color=GRID, lw=0.5, zorder=0); cx.set_axisbelow(True)
cx.set_xlabel("mean accuracy, four Tier 1 sets (%)", fontsize=FS, color=MUTED, labelpad=2, x=0.0, ha="center")
cx.plot([sup, sup], [-0.6, len(rows) - 0.4], color=AQUA, lw=0.7, ls=(0, (2.5, 2)), zorder=1)
for i, (lb, v, c) in enumerate(rows):
    cx.plot([55, v], [i, i], color=c, lw=1.1, alpha=0.35, zorder=2, solid_capstyle="butt")
    cx.plot([v], [i], marker="^" if c == INK else ("D" if c == GREY_D else "o"), ms=5.2, mfc="none" if c == GREY_D else c, mec=INK if c == GREY_D else "white", mew=0.9 if c == GREY_D else 0.7, ls="none", zorder=5)
    if c == AQUA: cx.plot([smin, smax], [i, i], color=AQUA_D, lw=1.4, zorder=4, solid_capstyle="butt")
    cx.text(53.6, i, lb, ha="right", va="center", fontsize=FS, color=INK, fontweight="bold" if c == AQUA else "normal", clip_on=False)
    cx.text(86.2, i, half_up(v, 1), ha="left", va="center", fontsize=6.5, color=AQUA_D if c == AQUA else INK, fontweight="bold" if c == AQUA else "normal", clip_on=False)

# ---------------- (d) calibration error on Tier 2, as shipped and after temperature scaling ----------------
ece = lambda a: (O["temperature"][a]["_mean_T2"]["ece_before"], O["temperature"][a]["_mean_T2"]["ece_after"])
T2SETS = ["wildframe", "intentgrasp", "brighter", "arxivfresh"]
for a in O["temperature"]:                                     # as-shipped value must equal the mean of the four per-set ECEs in the main table
    assert abs(ece(a)[0] - sum(O["main"][a][s]["ece"] for s in T2SETS) / 4) < 6e-5, a
grp = [[(NAME[a], a, BLUE) for a in sorted(DM, key=lambda a: ece(a)[0])], [(NAME[a], a, INK) for a in sorted(HOSTED, key=lambda a: ece(a)[0])],
       [("DeBERTa NLI", "deberta_nli", GREY_D)], [(lb, a, GREY_D) for a, lb in QWEN]]
title(2.44, BOT + BH + 0.25, "d", "Calibration error on Tier 2")
ex = axes(3.44, BOT, 1.06, BH); nrow = sum(len(g) for g in grp) + 1
ex.set_xlim(0.08, 0.32); ex.set_ylim(nrow - 0.4, -0.6); bare(ex); ex.set_yticks([]); ex.set_xticks([0.1, 0.2, 0.3])
ex.grid(axis="x", color=GRID, lw=0.5, zorder=0); ex.set_axisbelow(True)
ex.set_xlabel("ECE, mean of the four Tier 2 sets\n(orange: worse after scaling)", fontsize=FS, color=MUTED, labelpad=2, linespacing=1.15, x=0.18)
i = 0
for gi, g in enumerate(grp):
    if gi == 3:
        ex.text(0.074, i, "PLAIN QWEN3.5", ha="right", va="center", fontsize=6.5, fontweight="bold", color=MUTED, clip_on=False); i += 1
    for lb, a, c in g:
        b, af = ece(a); worse = af > b + 0.0005
        ex.plot([b, af], [i, i], color=ORANGE if worse else c, lw=1.5, alpha=1.0 if worse else 0.45, zorder=3, solid_capstyle="butt")
        ex.plot([b], [i], marker="o", ms=4.3, mfc="white", mec=c if c != GREY_D else MUTED, mew=0.9, ls="none", zorder=5)
        ex.plot([af], [i], marker="o", ms=4.3, mfc=ORANGE if worse else (c if c != GREY_D else MUTED), mec="white", mew=0.5, ls="none", zorder=6)
        ex.text(0.074, i, lb, ha="right", va="center", fontsize=6.5, color=INK if gi < 3 else MUTED, clip_on=False); i += 1
yl = (BOT + BH + 0.12) / Ht
fig.add_artist(Line2D([2.52 / W], [yl], marker="o", ms=4.3, mfc="white", mec=INK, mew=0.9, ls="none")); fig.text(2.60 / W, yl, "as shipped", fontsize=6.5, color=MUTED, va="center", ha="left")
fig.add_artist(Line2D([3.26 / W], [yl], marker="o", ms=4.3, mfc=INK, mec="white", mew=0.5, ls="none")); fig.text(3.34 / W, yl, "after temperature scaling", fontsize=6.5, color=MUTED, va="center", ha="left")

# ---------------- (e) option-order flips ----------------
q = [flip(a) for a, _ in QWEN]
rows = sorted([(NAME[a], flip(a), BLUE) for a in DM] + [(NAME[a], flip(a), INK) for a in HOSTED] + [("DeBERTa NLI", flip("deberta_nli"), GREY_D)], key=lambda r: r[1])
dx_ = axes(5.72, BOT, 1.16, BH); title(4.70, BOT + BH + 0.25, "e", "Answers changed by option order")
dx_.set_xlim(0, 46); dx_.set_ylim(len(rows) + 0.85, -0.6); bare(dx_); dx_.set_yticks([]); dx_.set_xticks([0, 10, 20, 30, 40])
dx_.grid(axis="x", color=GRID, lw=0.5, zorder=0); dx_.set_axisbelow(True)
dx_.set_xlabel("items whose answer changes (%),\nmean of eight sets", fontsize=FS, color=MUTED, labelpad=2, linespacing=1.15)
for i, (lb, v, c) in enumerate(rows):
    dx_.barh(i, max(v, 0.25), height=0.58, color=c, zorder=3, linewidth=0)
    dx_.text(-1.4, i, lb, ha="right", va="center", fontsize=FS, clip_on=False)
    dx_.text(v + 1.0, i, half_up(v) if (v == 0 or v >= 0.5) else "<1", ha="left", va="center", fontsize=6.5, color=INK)
i = len(rows) + 0.25
dx_.barh(i, max(q) - min(q), left=min(q), height=0.58, color=GREY_M, zorder=3, linewidth=0)
dx_.plot(q, [i] * len(q), marker="|", ms=4.2, mec=MUTED, mew=0.8, ls="none", zorder=4)
dx_.text(-1.4, i, "6 plain Qwen3.5 models,\noption scoring", ha="right", va="center", fontsize=FS, clip_on=False, linespacing=1.1)
dx_.text(min(q) - 1.0, i, f"{half_up(min(q))}–{half_up(max(q))}", ha="right", va="center", fontsize=6.5, color=INK)
save(fig, f"{H}/fig5_bench"); print("ok")
