"""Fig. (taxonomy, appendix): five axes with the number of studies in each class, from analysis/numbers.json.
Writes fig2_taxonomy.tex and compiles it (tectonic). The previous matplotlib version is in figs/old/."""
import json, os
from build_tikz import build
H = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(f"{H}/../analysis/numbers.json"))
tot = N["corpus"]["studies"]; A, R, C, T, U = N["access"], N["readout"], N["construction"], N["dtypes"], N["use"]
cols = [
 ("Access", "how a study reaches the model",
  [("Open weights", A["open_weights"]), ("Closed API", A["closed_api"]), ("Both", A["both"])], None),
 ("Readout", "how option scores are produced",
  [("Hidden (black box)", R["api_black_box"]), ("Decision head", R["decision_head"]), ("Label logits, one pass", R["label_logits_one_pass"]),
   ("Non-autoregressive", R["non_autoregressive"]), ("Looped backbone", R["looped"]), ("Prefill only", R["prefill_only"])],
  f"{R['other'] + R['unclear']} other or unclear"),
 ("Construction", "how the model is obtained",
  [("Existing model, as is", C["none_uses_existing"]), ("Fine-tuning or LoRA", C["finetune_or_lora"]), ("Distillation", C["distillation"]),
   ("Reinforcement learning", C["rl"]), ("Trained from scratch", C["from_scratch"])],
  f"{C['prompting_only'] + C['unclear']} prompting only or unclear"),
 ("Decision type", "what the model is asked",
  [("Categorical", T["categorical"]), ("Binary", T["binary"]), ("Several questions", T["multi_question"]), ("Score", T["score"]),
   ("Ordinal", T["ordinal"]), ("Ranking", T["ranking"])], "several per study possible"),
 ("Use pattern", "where it sits in a system",
  [("Standalone classifier", U["standalone_classifier"]), ("Router or gate in agents", U["router_gate_in_agent"]), ("Cascade to an LLM", U["cascade_escalation"]),
   ("Judge or evaluator", U["judge_evaluator"]), ("Guardrail or filter", U["guardrail_filter"]), ("Reranker, retrieval", U["reranker_retrieval"]),
   ("Reward signal", U["reward_signal"]), ("Simulated people", U["simulator_of_people"])], "several per study possible"),
]
CW, GAP, RH, TOP = 3.45, 0.235, 0.56, 5.72            # column width, gap, row height, y of the top of the row area (cm)
L = []
L.append(r"\shadow{(6.45,6.92)}{(11.74,7.50)}")
L.append(r"\draw[card,draw=cInk,fill=cInk] (6.45,6.92) rectangle (11.74,7.50);")
L.append(rf"\node[font=\fs{{7.6}}\bfseries,text=white,inner sep=0pt] at (9.095,7.21) {{Typed decision models\enspace·\enspace {tot} studies}};")
L.append(r"\draw[cLine,line width=0.6pt] (9.095,6.92) -- (9.095,6.74);")
NOTE_Y = min(TOP - len(c[2]) * RH - 0.10 for c in cols) - 0.27
for i, (head, sub, rows, note) in enumerate(cols):
    x = i * (CW + GAP); xc = x + CW / 2; yb = TOP - len(rows) * RH - 0.10
    L.append(rf"\draw[cLine,line width=0.6pt,rounded corners=2pt] (9.095,6.74) -| ({xc:.3f},6.52);")
    L.append(rf"\shadow{{({x:.3f},{yb:.3f})}}{{({x + CW:.3f},6.52)}}")
    L.append(rf"\draw[card,draw=cBlue,line width=0.6pt] ({x:.3f},{yb:.3f}) rectangle ({x + CW:.3f},6.52);")
    L.append(rf"\fill[cBlue,rounded corners=2.5pt] ({x:.3f},5.80) rectangle ({x + CW:.3f},6.52); \fill[cBlue] ({x:.3f},5.80) rectangle ({x + CW:.3f},5.95);")
    L.append(rf"\node[font=\fs{{7.8}}\bfseries,text=white,inner sep=0pt,anchor=west] at ({x + 0.16:.3f},6.31) {{{head}}};")
    L.append(rf"\node[font=\fs{{6}},text=white,inner sep=0pt,anchor=west] at ({x + 0.16:.3f},6.01) {{{sub}}};")
    for j, (lab, n) in enumerate(rows):
        y = TOP - (j + 0.5) * RH; w = (CW - 0.32) * n / tot
        L.append(rf"\node[txt,anchor=west,font=\fs{{6.6}}] at ({x + 0.16:.3f},{y + 0.07:.3f}) {{{lab}}};")
        L.append(rf"\node[font=\fs{{6.8}}\bfseries,text=cBlueD,inner sep=0pt,anchor=east] at ({x + CW - 0.16:.3f},{y + 0.07:.3f}) {{{n}}};")
        L.append(rf"\fill[cGreyL] ({x + 0.16:.3f},{y - 0.20:.3f}) rectangle ({x + CW - 0.16:.3f},{y - 0.135:.3f});")
        L.append(rf"\fill[cBlue] ({x + 0.16:.3f},{y - 0.20:.3f}) rectangle ({x + 0.16 + max(w, 0.03):.3f},{y - 0.135:.3f});")
    if note: L.append(rf"\node[mut,anchor=base west,font=\fs{{6.5}}] at ({x + 0.16:.3f},{NOTE_Y:.3f}) {{{note}}};")   # one baseline for all column notes
L.append(rf"\node[mut,anchor=base west,font=\fs{{6.5}}] at (0,0.50) {{Number of studies in each class; bars show the share of all {tot} studies.}};")
TEX = r"""% Fig. taxonomy: written by fig2_taxonomy.py, do not edit by hand.
\documentclass[tikz,border=0pt]{standalone}
\input{figstyle}
\begin{document}
\begin{tikzpicture}[x=1cm,y=1cm]
\useasboundingbox (0,0.36) rectangle (18.19,7.56);
""" + "\n".join(L) + r"""
\end{tikzpicture}
\end{document}
"""
open(f"{H}/fig2_taxonomy.tex", "w").write(TEX); build("fig2_taxonomy")
