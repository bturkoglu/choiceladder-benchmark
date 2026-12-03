"""Writes tex/tables/tab_exp.tex from results/stage1_analysis.json and results/sup_analysis.json (stage-1 benchmark table)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(f"{H}/results/stage1_analysis.json"))
T2 = ["wildframe", "intentgrasp", "brighter", "arxivfresh"]; M = O["main"]
def row(a, name, delta=""):
    m = M[a]; acc = " & ".join(f"{100 * m[s]['acc']:.1f}" for s in T2)
    t2 = 100 * m["_mean"]["tier2_acc"]; t1 = 100 * m["_mean"]["tier1_acc"]
    ece = f"{sum(m[s]['ece'] for s in T2) / 4:.2f}" if "ece" in m["wildframe"] else "--"
    fl = f"{100 * O['flips'][a]['_mean']:.0f}" if a in O["flips"] else "--"
    lat = O["latency"][a]["median"] * 1000; lat = f"{lat:.0f}" if lat >= 10 else f"{lat:.0f}"
    return f"{name} & {acc} & {t2:.1f} & {t1:.1f} & {delta} & {ece} & {fl} & {lat}\\\\"
def d(a):
    e = O["primary"][a]["tier2_diff"]; f = lambda x: f"$-${abs(x):.1f}" if x < 0 else f"{x:.1f}"
    return f"{'+' if e[0] >= 0 else ''}{f(e[0])} [{f(e[1])}, {f(e[2])}]"
R = []
R.append(r"\multicolumn{11}{@{}l}{\textit{Open decision models (difference to the primary comparator in the next block)}}\\")
for a, n in [("kev08", "Kev-0.8B"), ("decider2b", "Decider-2B"), ("kev4", "Kev-4B"), ("laya", "Laya"), ("beveridge", "Beveridge-Large-C")]:
    R.append(row(a, n, d(a)))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Comparators without decision training: option scoring, zero-shot NLI, greedy generation}}\\")
for a, n in [("qwen08base", "Qwen3.5-0.8B-Base"), ("qwen2base", "Qwen3.5-2B-Base"), ("qwen4base", "Qwen3.5-4B-Base"),
             ("qwen08inst", "Qwen3.5-0.8B"), ("qwen2inst", "Qwen3.5-2B"), ("qwen4inst", "Qwen3.5-4B"), ("deberta_nli", "DeBERTa-v3-large NLI"),
             ("qwen08inst_gen", "Qwen3.5-0.8B, generation"), ("qwen2inst_gen", "Qwen3.5-2B, generation"), ("qwen4inst_gen", "Qwen3.5-4B, generation")]:
    R.append(row(a, n))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Hosted services (reference points; latency is API round trip)}}\\")
for a, n in [("jev114", "Jev (jev-1.14.0)"), ("geminidec1", "Gemini Decision 1"), ("gpt6luna", "OpenAI Decisions (gpt-6-luna)")]:
    R.append(row(a, n))
S = json.load(open(f"{H}/results/sup_analysis.json"))
R.append(r"\midrule\multicolumn{11}{@{}l}{\textit{Supervised reference (A5): ModernBERT-large trained on each Tier~1 training split, mean of 3 seeds; Tier~1 only}}\\")
R.append(f"ModernBERT-large, supervised & -- & -- & -- & -- & -- & {100 * S['summary']['_tier1_mean']['acc']['mean']:.1f} & & -- & -- & {1000 * S['latency']['mbert_sup']['median']:.0f}\\\\")
ch = " & ".join(f"{100 * M['laya'][s]['chance']:.1f}" for s in T2)
R.append(r"\midrule " + f"Chance & {ch} & & & & & & \\\\")
tex = r"""\begin{table*}[t]\centering
\caption{Benchmark on the same items (500 items per set, 396 for IntentGrasp): accuracy (\%) on the four Tier~2 sets with no declared training overlap, mean over Tier~2 and Tier~1, the Tier~2 difference of each open decision model to its primary comparator (points, paired bootstrap 95\% interval), mean expected calibration error on Tier~2 as shipped, share of items whose answer changes under three option reorderings (\%; 250 items per set, mean over all eight sets), and median latency per decision (ms; open models on one NVIDIA L4 at batch size one). Primary comparators: Kev-0.8B, Decider-2B and Kev-4B against the Qwen3.5 base model of the same size; Laya and Beveridge against DeBERTa-v3-large NLI. Generation rows have no probabilities and were not reordered. The supervised reference has a fixed label head, so option order does not apply; Tier~2 sets have no training split.}\label{tab:exp}
\footnotesize\setlength{\tabcolsep}{3.2pt}\renewcommand{\arraystretch}{1.05}
\begin{tabularx}{\textwidth}{@{}X r r r r r r c r r r@{}}\toprule
\dmhead Model & WildFrame & IntentGr. & BRIGHTER & arXiv-fresh & Tier 2 & Tier 1 & $\Delta$ Tier 2 [95\% CI] & ECE & Flips & ms\\\midrule
""" + "\n".join(R) + r"""
\bottomrule\end{tabularx}
\end{table*}"""
open(f"{H}/../tex/tables/tab_exp.tex", "w").write(tex + "\n"); print(tex)
