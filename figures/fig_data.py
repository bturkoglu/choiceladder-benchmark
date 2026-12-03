"""Data figures from analysis/numbers.json: fig3_timeline (single column) and fig4_evidence (full width).
Run with dm-survey/.venv/bin/python figs/fig_data.py. The previous version of this script is in figs/old/."""
import json, os, datetime as dt
from mplstyle import *
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(os.path.join(H, "..", "analysis", "numbers.json")))

# ---------------- Fig. 3: studies per week ----------------
def timeline():
    wk = {k: v for k, v in N["weekly"].items() if k >= "2026-09-14"}
    starts = [dt.date.fromisoformat(k[:10]) for k in wk]; vals = list(wk.values())
    fig = plt.figure(figsize=(3.5, 1.95)); ax = fig.add_axes([0.105, 0.15, 0.775, 0.70])
    cutoff = dt.date(2026, 11, 30)
    for s, v in zip(starts, vals):
        part = s >= cutoff                                    # last bar: the cut-off day only
        ax.bar(s + dt.timedelta(days=0.55), v, width=5.9, align="edge", color=BLUE_M if part else BLUE, linewidth=0, zorder=3)
    ax.text(starts[-1] + dt.timedelta(days=3.5), vals[-1] + 3, "30 Nov\nonly", ha="center", va="bottom", fontsize=6, color=MUTED, linespacing=1.05)
    cum = 0; cx, cy = [starts[0]], [0]
    for s, v in zip(starts, vals): cum += v; cx.append(min(s + dt.timedelta(days=7), cutoff + dt.timedelta(days=1))); cy.append(cum)
    ax2 = ax.twinx(); ax2.plot(cx, cy, color=INK, lw=1.0, marker="o", ms=2.1, mfc="white", mec=INK, mew=0.7, zorder=5, clip_on=False)
    ax2.annotate(f"{cy[-1]} studies", (cx[-1], cy[-1]), xytext=(-4, 4), textcoords="offset points", ha="right", va="bottom", fontsize=6.5, fontweight="bold")
    ax.set_ylim(0, 105); ax2.set_ylim(0, 105 * 8); ax.set_yticks([0, 25, 50, 75, 100]); ax2.set_yticks([0, 200, 400, 600, 800])
    ax.set_xlim(dt.date(2026, 9, 12), dt.date(2026, 12, 8))
    for a in (ax, ax2): bare(a); a.tick_params(axis="y", length=0)
    ax2.tick_params(axis="y", labelcolor=MUTED)
    ax.grid(axis="y", color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
    ax.set_xticks([dt.date(2026, 9, 15), dt.date(2026, 10, 1), dt.date(2026, 10, 15), dt.date(2026, 11, 1), dt.date(2026, 11, 15), dt.date(2026, 11, 30)])
    ax.set_xticklabels(["15 Sep", "1 Oct", "15 Oct", "1 Nov", "15 Nov", "30 Nov"])
    ax.annotate("New studies per week", (0, 1), xycoords="axes fraction", xytext=(-22, 8), textcoords="offset points", fontsize=6.8, color=BLUE_D, fontweight="bold", ha="left")
    ax.annotate("Cumulative", (1, 1), xycoords="axes fraction", xytext=(22, 8), textcoords="offset points", fontsize=6.8, color=INK, fontweight="bold", ha="right")
    for d, lab, ha, dx in [(dt.date(2026, 9, 15), "Jev released", "left", 4), (dt.date(2026, 11, 11), "Gemini Decision 1", "right", -4)]:
        ax.plot([d, d], [0, 97], color=LINE, lw=0.6, ls=(0, (2.5, 2)), zorder=2)
        ax.annotate(lab, (d, 97), xytext=(dx, 0), textcoords="offset points", ha=ha, va="center", fontsize=6.2, color=INK,
                    bbox=dict(boxstyle="round,pad=0.22,rounding_size=0.6", fc="white", ec=LINE, lw=0.5), zorder=6)
    save(fig, f"{H}/fig3_timeline")

# ---------------- Fig. 4: outcomes against the strongest baseline ----------------
ROW, HEAD, GAP, BARH, NOTE, RULE = 1.0, 0.80, 0.38, 0.62, 0.66, 0.22
KS = ("better", "mixed", "tied", "worse")
def pct(s, k): return 100 * s[k] / s["n"]                      # shares from the counts, not from the rounded percentages
def stackpanel(fig, x_in, lab_w, bar_w, top_in, groups, letter, title, total_units, unit_in):
    """One panel: groups = [(header, [(row label, stats[, options]), ...]), ...]; options: rule (thin line above), note (text below)."""
    W, Hh = fig.get_size_inches(); h_in = total_units * unit_in
    ax = fig.add_axes([(x_in + lab_w) / W, (top_in - h_in) / Hh, bar_w / W, h_in / Hh]); ax.set_xlim(0, 100); ax.set_ylim(total_units, 0); ax.axis("off")
    aspect = (total_units / h_in) / (100 / bar_w)             # y data units per x data unit, for round corners
    xl = -100 * lab_w / bar_w; y = 0.0
    for gi, (head, rows) in enumerate(groups):
        if gi: y += GAP
        ax.text(xl, y + HEAD * 0.55, head, fontsize=6.5, fontweight="bold", color=MUTED, va="center", ha="left", clip_on=False)
        if gi == 0: ax.text(103, y + HEAD * 0.55, "n", fontsize=6.8, fontstyle="italic", color=MUTED, va="center", ha="left", clip_on=False)
        y += HEAD
        for row in rows:
            lab, s = row[0], row[1]; opt = row[2] if len(row) > 2 else {}
            if opt.get("rule"):
                y += RULE; ax.plot([xl, 122], [y - RULE / 2 + 0.02] * 2, color=GREY_D, lw=0.5, clip_on=False)
            yc = y + ROW / 2
            clip = FancyBboxPatch((0, yc - BARH / 2), 100, BARH, boxstyle="round,pad=0,rounding_size=1.6", mutation_aspect=aspect, transform=ax.transData, fc="none", ec="none")
            ax.add_patch(clip); left = 0.0
            for k in KS:
                w = pct(s, k)
                if w <= 0: continue
                r = Rectangle((left + (0.5 if left else 0), yc - BARH / 2), w - (0.5 if left else 0), BARH, fc=OUTCOME[k], ec="none"); ax.add_patch(r); r.set_clip_path(clip)
                if w >= 5:                                     # every segment of 5% or more is labelled, rounded half up
                    ax.text(left + w / 2 + (0.25 if left else 0), yc + 0.02, half_up(w), ha="center", va="center", fontsize=6.5,
                            color="white" if k in ("better", "worse") else INK, fontweight="bold" if k in ("better", "worse") else "normal")
                left += w
            ax.text(-4, yc, lab, ha="right", va="center", fontsize=6.8, color=INK, clip_on=False)
            ax.text(103, yc, f"{s['n']}", ha="left", va="center", fontsize=6.8, color=MUTED, clip_on=False)
            y += ROW
            if opt.get("note"):
                ax.text(100, y + NOTE * 0.42, opt["note"], ha="right", va="center", fontsize=6.5, fontstyle="italic", color=MUTED, clip_on=False); y += NOTE
    fig.text((x_in + 0.02) / W, (top_in + 0.10) / Hh, f"({letter})", fontsize=8, fontweight="bold", va="bottom", ha="left")
    fig.text((x_in + 0.02) / W + 0.027, (top_in + 0.10) / Hh, title, fontsize=7.4, va="bottom", ha="left")
    return x_in + lab_w + bar_w

def evidence():
    BN, R, S, RB, O = N["by_base"], N["by_role"], N["splits"], N["role_x_base"], N["overall"]
    main = ["generative_llm", "finetuned_encoder_or_classifier", "other_decision_model", "llm_logprob_readout", "rules_or_majority"]
    other = {k: O[k] - sum(BN[b][k] for b in main) for k in KS + ("n",)}      # embedding/kNN (10) and other or human baselines (8)
    assert other["n"] == sum(other[k] for k in KS) and sum(BN[b]["n"] for b in main) + other["n"] == O["n"]
    ga = [("ALL STUDIES WITH A COMPARISON", [("All comparisons", O)]),
          ("STRONGEST BASELINE IS A \u2026", [("Generative LLM", BN["generative_llm"]), ("Fine-tuned classifier", BN["finetuned_encoder_or_classifier"]),
                                              ("Other decision model", BN["other_decision_model"]), ("Label-probability readout", BN["llm_logprob_readout"]),
                                              ("Rules or majority class", BN["rules_or_majority"]), ("Other baseline", other)])]
    gb = [("WHO RAN THE STUDY", [("Builders", R["builder"]), ("Independent", R["independent"]),
                                 ("Attack studies", R["attack"], dict(rule=True, note=f"reported separately, not in the {O['n']}"))]),
          ("STATISTICAL TEST OR INTERVAL", [("Reported", S["stat=True"]), ("Not reported", S["stat=False"])]),
          ("PREREGISTERED", [("Yes", S["prereg=True"]), ("No", S["prereg=False"])])]
    gc = [("VS. A GENERATIVE LLM", [("Builders", RB["generative_llm|builder"]), ("Independent", RB["generative_llm|independent"])]),
          ("VS. A FINE-TUNED CLASSIFIER", [("Builders", RB["finetuned_encoder_or_classifier|builder"]), ("Independent", RB["finetuned_encoder_or_classifier|independent"])]),
          ("VS. ANOTHER DECISION MODEL", [("Builders", RB["other_decision_model|builder"]), ("Independent", RB["other_decision_model|independent"])])]
    def units(g):
        u = GAP * (len(g) - 1)
        for _, rows in g:
            u += HEAD + sum(ROW + (RULE if len(r) > 2 and r[2].get("rule") else 0) + (NOTE if len(r) > 2 and r[2].get("note") else 0) for r in rows)
        return u
    total = max(units(ga), units(gb), units(gc)); unit_in = 0.205; Hf = total * unit_in + 0.30 + 0.40
    fig = plt.figure(figsize=(7.16, Hf)); top = Hf - 0.30
    bw = 1.15
    x = stackpanel(fig, 0.02, 1.20, bw, top, ga, "a", "By the strongest baseline tested", total, unit_in)
    x = stackpanel(fig, x + 0.36, 0.80, bw, top, gb, "b", "By author role and study design", total, unit_in)
    x = stackpanel(fig, x + 0.36, 0.66, bw, top, gc, "c", "Author role within baseline class", total, unit_in)
    # legend
    W, Hh = fig.get_size_inches()
    xi = 0.04; fig.text(xi / W, 0.11 / Hh, "The decision model was", fontsize=7, color=MUTED, ha="left", va="center"); xi += 1.18
    for k, adv in [("better", 0.60), ("mixed", 0.58), ("tied", 0.47), ("worse", 0.59)]:
        fig.patches.append(FancyBboxPatch((xi / W, 0.06 / Hh), 0.14 / W, 0.10 / Hh, boxstyle="round,pad=0,rounding_size=0.003", transform=fig.transFigure, fc=OUTCOME[k], ec="none"))
        fig.text((xi + 0.18) / W, 0.11 / Hh, k, fontsize=7, color=INK, ha="left", va="center"); xi += adv
    fig.text(xi / W, 0.11 / Hh, "than the strongest baseline the study tested (% of n comparisons)", fontsize=7, color=MUTED, ha="left", va="center")
    save(fig, f"{H}/fig4_evidence")

if __name__ == "__main__":
    timeline(); evidence(); print("ok")
