"""Fig. 2: taxonomy map with study counts (five axes). Run with dm-survey/.venv/bin/python."""
import json, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(os.path.join(H, "..", "analysis", "numbers.json")))
INK, MUTED, BLUE, LBLUE = "#0b0b0b", "#52514e", "#2a78d6", "#dbe8f8"
plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
tot = N["corpus"]["studies"]
A = N["access"]; R = N["readout"]; C = N["construction"]; T = N["dtypes"]; U = N["use"]
cols = [
 ("Access", [("Open weights", A.get("open_weights", 0)), ("Closed API", A.get("closed_api", 0)), ("Both", A.get("both", 0))]),
 ("Readout", [("Hidden (closed API)", R.get("api_black_box", 0)), ("Decision head", R.get("decision_head", 0)),
              ("Label logits, one pass", R.get("label_logits_one_pass", 0)), ("Non-autoregressive", R.get("non_autoregressive", 0)),
              ("Looped / prefill only", R.get("looped", 0) + R.get("prefill_only", 0))]),
 ("Construction", [("Existing model as is", C.get("none_uses_existing", 0)), ("Fine-tune or LoRA", C.get("finetune_or_lora", 0)),
                   ("Distillation", C.get("distillation", 0)), ("Reinforcement learn.", C.get("rl", 0)), ("From scratch", C.get("from_scratch", 0))]),
 ("Decision type", [("Categorical", T.get("categorical", 0)), ("Binary", T.get("binary", 0)), ("Ordinal", T.get("ordinal", 0)),
                    ("Score", T.get("score", 0)), ("Several questions", T.get("multi_question", 0)), ("Ranking", T.get("ranking", 0))]),
 ("Use pattern", [("Standalone classifier", U.get("standalone_classifier", 0)), ("Router or gate (agents)", U.get("router_gate_in_agent", 0)),
                  ("Cascade to an LLM", U.get("cascade_escalation", 0)), ("Judge or evaluator", U.get("judge_evaluator", 0)),
                  ("Guardrail or filter", U.get("guardrail_filter", 0)), ("Reranker, retrieval", U.get("reranker_retrieval", 0)),
                  ("Reward signal", U.get("reward_signal", 0)), ("Simulated people", U.get("simulator_of_people", 0))]),
]
W, gap, bh, vg = 19.0, 1.25, 2.3, 0.42
fig, ax = plt.subplots(figsize=(7.16, 2.9)); ax.set_xlim(0, 5 * W + 4 * gap); ax.set_ylim(-4.6, 25.0); ax.axis("off")
for i, (head, items) in enumerate(cols):
    x = i * (W + gap)
    ax.add_patch(FancyBboxPatch((x, 22.2), W, 2.4, boxstyle="round,pad=0,rounding_size=0.6", fc=BLUE, ec=BLUE))
    ax.text(x + W / 2, 23.4, head, ha="center", va="center", color="white", fontweight="bold", fontsize=7.4)
    for j, (lab, n) in enumerate(items):
        y = 22.2 - (j + 1) * (bh + vg)
        ax.add_patch(FancyBboxPatch((x, y), W, bh, boxstyle="round,pad=0,rounding_size=0.5", fc="white", ec="#9dbfe9", lw=0.7))
        ax.add_patch(plt.Rectangle((x + 0.5, y + 0.3), (W - 1.0) * n / tot, 0.38, fc=LBLUE, ec="none"))
        ax.text(x + 0.6, y + 1.45, lab, va="center", fontsize=5.9, color=INK)
        ax.text(x + W - 0.6, y + 1.45, f"{n}", va="center", ha="right", fontsize=5.9, color=BLUE, fontweight="bold")
ax.text(0, -3.9, f"Counts over {tot} studies (Sep–Nov 2026); bars show the share of all studies. Decision type and use pattern can take several\n"
        "values per study. Readout is hidden when a study only calls a closed API; it is other or unclear in the remaining studies.", fontsize=5.8, color=MUTED)
ax.set_position([0.005, 0.01, 0.99, 0.98]); fig.savefig(f"{H}/fig2_taxonomy.pdf"); fig.savefig(f"{H}/fig2_taxonomy.png", dpi=220)
print("ok")
