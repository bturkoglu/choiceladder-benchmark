"""Data figures from analysis/numbers.json: fig3_timeline, fig4_evidence. Run with dm-survey/.venv/bin/python."""
import json, os, datetime as dt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(os.path.join(H, "..", "analysis", "numbers.json")))
INK, MUTED, BLUE, GRID = "#0b0b0b", "#52514e", "#2a78d6", "#e5e4e0"
COL = {"better": "#2a78d6", "mixed": "#c9c8c3", "tied": "#8f8e89", "worse": "#d9822b"}
plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans", "axes.edgecolor": INK, "axes.linewidth": 0.6})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

# ---------------- Fig. 3: studies per week ----------------
wk = {k: v for k, v in N["weekly"].items() if k >= "2026-09-14"}
starts = [dt.date.fromisoformat(k[:10]) for k in wk]; vals = list(wk.values())
fig, ax = plt.subplots(figsize=(3.5, 1.9))
ax.bar(starts, vals, width=5.6, align="edge", color=BLUE, edgecolor="white", linewidth=0.5)
cum = 0; cx, cy = [], []
for s, v in zip(starts, vals): cum += v; cx.append(s + dt.timedelta(days=7)); cy.append(cum)
ax2 = ax.twinx(); ax2.plot(cx, cy, color=INK, lw=1.0, marker="o", ms=2)
ax2.set_ylabel("Cumulative", color=INK); ax2.spines["top"].set_visible(False); ax2.set_ylim(0, max(cy) * 1.45)
for d, lab, ha, off in [(dt.date(2026, 9, 15), "Jev\n15 Sep", "left", 0.8), (dt.date(2026, 11, 11), "Gemini Decision 1\n11 Nov", "right", -0.8)]:
    ax.axvline(d, color=MUTED, lw=0.6, ls="--"); ax.text(d + dt.timedelta(days=off), max(vals) * 1.4, lab, fontsize=5.8, color=MUTED, va="top", ha=ha, bbox=dict(fc="white", ec="none", pad=0.6))
ax.set_ylabel("New studies per week"); ax.set_ylim(0, max(vals) * 1.45); clean(ax)
ax.set_xticks([dt.date(2026, 9, 15), dt.date(2026, 10, 1), dt.date(2026, 10, 15), dt.date(2026, 11, 1), dt.date(2026, 11, 15)])
ax.set_xticklabels(["15 Sep", "1 Oct", "15 Oct", "1 Nov", "15 Nov"]); ax.grid(axis="y", color=GRID, lw=0.5); ax.set_axisbelow(True)
fig.tight_layout(pad=0.3); fig.savefig(f"{H}/fig3_timeline.pdf"); fig.savefig(f"{H}/fig3_timeline.png", dpi=220)

# ---------------- Fig. 4: evidence ----------------
def stack(ax, rows, title, note=None):
    ys = list(range(len(rows)))[::-1]
    for y, (lab, s) in zip(ys, rows):
        left = 0
        for k in ["better", "mixed", "tied", "worse"]:
            w = s[f"{k}_pct"] or 0
            ax.barh(y, w, left=left, color=COL[k], height=0.66, edgecolor="white", linewidth=0.6)
            if w >= 9: ax.text(left + w / 2, y, f"{w:.0f}", ha="center", va="center", fontsize=5.4, color="white" if k in ("better", "worse", "tied") else INK)
            left += w
        ax.text(101.5, y, f"{s['n']}", va="center", fontsize=5.6, color=MUTED)
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows]); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_title(title, loc="left", fontsize=7.3, pad=4); clean(ax); ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Share of studies with a comparison (%)")
BN = N["by_base"]; R = N["by_role"]; S = N["splits"]
rows_a = [("Generative LLM", BN["generative_llm"]), ("LLM log-prob readout", BN["llm_logprob_readout"]),
          ("Fine-tuned classifier", BN["finetuned_encoder_or_classifier"]), ("Other decision model", BN["other_decision_model"]),
          ("Rules or majority", BN["rules_or_majority"])]
rows_b = [("Builders", R["builder"]), ("Independent", R["independent"]),
          ("Attack studies", R["attack"]), ("With stat. test", S["stat=True"]),
          ("No stat. test", S["stat=False"]), ("Preregistered", S["prereg=True"]), ("Not prereg.", S["prereg=False"])]
RB = N["role_x_base"]
rows_c = [("Gen. LLM, builders", RB["generative_llm|builder"]), ("Gen. LLM, independent", RB["generative_llm|independent"]),
          ("Classifier, builders", RB["finetuned_encoder_or_classifier|builder"]), ("Classifier, independent", RB["finetuned_encoder_or_classifier|independent"]),
          ("Other DM, builders", RB["other_decision_model|builder"]), ("Other DM, independent", RB["other_decision_model|independent"])]
fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.5), gridspec_kw=dict(wspace=1.05))
stack(axs[0], rows_a, "(a) By strongest baseline tested")
stack(axs[1], rows_b, "(b) By role and study design")
stack(axs[2], rows_c, "(c) Role within baseline class")
for a in axs: a.set_xlabel("Share with a comparison (%)", fontsize=6.3); a.tick_params(axis="both", labelsize=6.0); a.title.set_fontsize(6.8)
h = [plt.Rectangle((0, 0), 1, 1, color=COL[k]) for k in COL]
fig.legend(h, ["Decision model better", "Mixed", "Tied", "Decision model worse"], loc="lower center", ncol=4, frameon=False,
           fontsize=6.3, bbox_to_anchor=(0.5, -0.02), handlelength=1.2)
fig.subplots_adjust(left=0.13, right=0.955, top=0.9, bottom=0.25)
fig.savefig(f"{H}/fig4_evidence.pdf"); fig.savefig(f"{H}/fig4_evidence.png", dpi=220)
print("ok")
