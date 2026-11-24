"""Fig. 1: the same question answered by a generative LLM and by a decision model."""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
INK, MUTED, BLUE, LBLUE, GREY, ORANGE = "#0b0b0b", "#52514e", "#2a78d6", "#dbe8f8", "#f2f1ee", "#c4661f"
plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7.16, 2.55)); ax.set_xlim(0, 100); ax.set_ylim(0, 36); ax.axis("off")
def box(x, y, w, h, fc="white", ec=INK, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=fc, ec=ec, lw=lw))
def arrow(x1, y1, x2, y2, c=MUTED): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", lw=0.8, color=c))
# shared input
box(1, 9.5, 21, 16.5, GREY, MUTED)
ax.text(11.5, 23.6, "Input", ha="center", fontweight="bold", fontsize=7.5)
ax.text(2.4, 21.2, "Ticket: “I was charged twice\nfor my order last week.”", va="top", fontsize=6.6)
ax.text(2.4, 16.2, "Question: which team?\nOptions: Billing | Shipping |\nTechnical | Other", va="top", fontsize=6.6, color=MUTED)
# top lane: generative
ax.text(25, 33.6, "(a) Generative LLM", fontweight="bold", fontsize=7.5)
arrow(22.4, 22, 27, 28)
box(27.5, 24.5, 15, 7, "white", INK)
ax.text(35, 28, "LLM writes\ntoken by token", ha="center", va="center", fontsize=6.6)
arrow(42.8, 28, 46.5, 28)
box(47, 24.5, 30, 7, "white", MUTED)
ax.text(48.2, 28, "“This looks like a payment issue,\nso the best team is Billing.”  ~40 tokens", va="center", fontsize=6.4, style="italic")
arrow(77.3, 28, 80.5, 28)
box(81, 24.5, 18, 7, "white", MUTED)
ax.text(90, 28, "Parse text → “Billing”\nno probability", ha="center", va="center", fontsize=6.4)
# bottom lane: decision model
ax.text(25, 17.6, "(b) LLM decision model", fontweight="bold", fontsize=7.5, color=BLUE)
arrow(22.4, 15, 27, 10, BLUE)
box(27.5, 4, 15, 9, LBLUE, BLUE, 1.0)
ax.text(35, 8.5, "One forward pass\nscores only the\ngiven options", ha="center", va="center", fontsize=6.6)
arrow(42.8, 8.5, 46.5, 8.5, BLUE)
opts = [("Billing", .86), ("Shipping", .07), ("Technical", .05), ("Other", .02)]
for i, (o, p) in enumerate(opts):
    y = 12.4 - i * 2.75
    ax.text(55.5, y, o, ha="right", va="center", fontsize=6.4)
    ax.add_patch(plt.Rectangle((56.3, y - .9), 20 * p, 1.8, fc=BLUE if i == 0 else "#9dbfe9", ec="none"))
    ax.text(56.8 + 20 * p, y, f"{p:.2f}", va="center", fontsize=6.2, color=INK)
arrow(76.5, 8.5, 80.5, 8.5, BLUE)
box(81, 4, 18, 9, LBLUE, BLUE, 1.0)
ax.text(90, 8.5, "Decide, abstain or\nescalate by threshold\n(e.g. act if p ≥ 0.8)", ha="center", va="center", fontsize=6.4)
ax.text(1, 1.0, "Same input, two ways to read the answer. (b) returns a probability for every caller-defined option and no free text; "
        "numbers are illustrative.", fontsize=6.0, color=MUTED)
fig.tight_layout(pad=0.2); fig.savefig("fig1_concept.pdf"); fig.savefig("fig1_concept.png", dpi=220)
