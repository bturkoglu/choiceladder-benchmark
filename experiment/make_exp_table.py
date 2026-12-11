"""Writes tex/tables/tab_exp.tex from results/stage1_analysis.json and results/sup_analysis.json (stage-1 benchmark table)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(f"{H}/results/stage1_analysis.json"))
T2 = ["wildframe", "intentgrasp", "brighter", "arxivfresh"]; M = O["main"]
def row(a, name, delta=""):
    m = M[a]; acc = " & ".join(f"{100 * m[s]['acc']:.1f}" for s in T2)
    t2 = 100 * m["_mean"]["tier2_acc"]; t1 = 100 * m["_mean"]["tier1_acc"]
    ece = f"{sum(m[s]['ece'] for s in T2) / 4:.2f}" if "ece" in m["wildframe"] else "--"
    v = 100 * O["flips"][a]["_mean"] if a in O["flips"] else None
    fl = "--" if v is None else ("$<$1" if 0 < v < 0.5 else f"{v:.0f}")
    lat = O["latency"][a]["median"] * 1000; lat = f"{lat:.0f}" if lat >= 10 else f"{lat:.0f}"
    if a in ("jev114", "geminidec1", "gpt6luna"): lat += "$^\\dagger$"
    return f"{name} & {acc} & {t2:.1f} & {t1:.1f} & {delta} & {ece} & {fl} & {lat}\\\\"
def d(a):
    e = O["primary"][a]["tier2_diff"]; f = lambda x: f"$-${abs(x):.1f}" if x < 0 else f"{x:.1f}"
    return f"{'+' if e[0] >= 0 else ''}{f(e[0])} [{f(e[1])}, {f(e[2])}]"
R = []
R.append(r"\multicolumn{11}{@{}l}{\textit{Open decision models}}\\")
for a, n in [("kev08", "Kev-0.8B"), ("decider2b", "Decider-2B"), ("kev4", "Kev-4B"), ("laya", "Laya"), ("beveridge", "Beveridge-Large-C")]:
    R.append(row(a, n, d(a)))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Comparators without decision training: option scoring, zero-shot NLI, greedy generation}}\\")
for a, n in [("qwen08base", "Qwen3.5-0.8B-Base, scoring"), ("qwen2base", "Qwen3.5-2B-Base, scoring"), ("qwen4base", "Qwen3.5-4B-Base, scoring"),
             ("qwen08inst", "Qwen3.5-0.8B, scoring"), ("qwen2inst", "Qwen3.5-2B, scoring"), ("qwen4inst", "Qwen3.5-4B, scoring"), ("deberta_nli", "DeBERTa-v3-large NLI"),
             ("qwen08inst_gen", "Qwen3.5-0.8B, generation"), ("qwen2inst_gen", "Qwen3.5-2B, generation"), ("qwen4inst_gen", "Qwen3.5-4B, generation")]:
    R.append(row(a, n))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Hosted services ($^\dagger$time of the API round trip)}}\\")
for a, n in [("jev114", "Jev (jev-1.14.0)"), ("geminidec1", "Gemini Decision 1"), ("gpt6luna", "OpenAI Decisions (gpt-6-luna)")]:
    R.append(row(a, n))
S = json.load(open(f"{H}/results/sup_analysis.json"))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Supervised reference: ModernBERT-large fine-tuned on each Tier~1 training split, mean of 3 seeds}}\\")
R.append(f"ModernBERT-large, supervised & -- & -- & -- & -- & -- & {100 * S['summary']['_tier1_mean']['acc']['mean']:.1f} & & -- & -- & {1000 * S['latency']['mbert_sup']['median']:.0f}\\\\")
ch = " & ".join(f"{100 * M['laya'][s]['chance']:.1f}" for s in T2)
R.append(r"\midrule " + f"Chance & {ch} & & & & & & \\\\")
tex = r"""\begin{table*}[t]\centering
\caption{ChoiceLadder results (500 items per set; 396 for IntentGrasp): accuracy (\%) on the four Tier~2 sets, the Tier~2 and Tier~1 means, the Tier~2 lead of each open decision model over its primary comparator (the base model read by option scoring for Kev and Decider, the NLI classifier for Laya and Beveridge; points, 95\% CI), mean ECE on Tier~2 as shipped, share of items whose answer changes when the options are reordered (\%), and median time per decision over all eight sets (ms). Generation returns no probabilities and was not rerun with reordered options, and the supervised reference ran on Tier~1 only (--)}\label{tab:exp}
\footnotesize\setlength{\tabcolsep}{3.2pt}\renewcommand{\arraystretch}{1.05}
\begin{tabularx}{\textwidth}{@{}X r r r r r r c r r r@{}}\toprule
\dmhead Model & WildFrame & IntentGr. & BRIGHTER & arXiv-fresh & Tier 2 & Tier 1 & $\Delta$ Tier 2 [95\% CI] & ECE & Flips & ms\\\midrule
""" + "\n".join(R) + r"""
\bottomrule\end{tabularx}
\end{table*}"""
open(f"{H}/../tex/tables/tab_exp.tex", "w").write(tex + "\n"); print(tex)
