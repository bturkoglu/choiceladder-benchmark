"""Writes tex/tables/tab_full.tex: every metric of Section V-C for every model, as means over the four Tier 2 sets
(flip rate and latency over all eight sets), from results/stage1_analysis.json. Added in v0.15 so that each defined metric
is reported; v0.16 adds the flip rate and gives the label-name swap for SST-5 and BRIGHTER separately."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(f"{H}/results/stage1_analysis.json"))
T2 = ["wildframe", "intentgrasp", "brighter", "arxivfresh"]; M = O["main"]
def mean(a, k): v = [M[a][s][k] for s in T2 if k in M[a][s]]; return sum(v) / len(v) if len(v) == 4 else None
def f(x, d=2, scale=1): return "--" if x is None else f"{scale * x:.{d}f}"
def row(a, name):
    tt = O["temperature"].get(a, {}).get("_mean_T2", {})
    sw = O["swap"].get(a); s5, sb = ("--", "--") if not sw else (f"{100 * sw['sst5']['changed']:.0f}", f"{100 * sw['brighter']['changed']:.0f}")
    fv = O["flips"].get(a, {}).get("_mean"); fl = "--" if fv is None else ("$<$1" if 0 < 100 * fv < 0.5 else f"{100 * fv:.0f}")
    lat = O["latency"][a]; dag = "$^\\dagger$" if a in ("jev114", "geminidec1", "gpt6luna") else ""
    return (f"{name} & {f(mean(a, 'acc'), 1, 100)} & {f(mean(a, 'macro_f1'), 1, 100)} & {f(mean(a, 'nll'))} & {f(mean(a, 'brier'))} & "
            f"{f(mean(a, 'ece'))} & {f(tt.get('ece_after'))} & {f(tt.get('nll_after'))} & {fl} & {s5} & {sb} & {1000 * lat['median']:.0f}{dag} & {1000 * lat['p95']:.0f}{dag}\\\\")
G = [("Open decision models", [("kev08", "Kev-0.8B"), ("decider2b", "Decider-2B"), ("kev4", "Kev-4B"), ("laya", "Laya"), ("beveridge", "Beveridge-Large-C")]),
     ("Comparators without decision training", [("qwen08base", "Qwen3.5-0.8B-Base, scoring"), ("qwen2base", "Qwen3.5-2B-Base, scoring"), ("qwen4base", "Qwen3.5-4B-Base, scoring"),
        ("qwen08inst", "Qwen3.5-0.8B, scoring"), ("qwen2inst", "Qwen3.5-2B, scoring"), ("qwen4inst", "Qwen3.5-4B, scoring"), ("deberta_nli", "DeBERTa-v3-large NLI"),
        ("qwen08inst_gen", "Qwen3.5-0.8B, generation"), ("qwen2inst_gen", "Qwen3.5-2B, generation"), ("qwen4inst_gen", "Qwen3.5-4B, generation")]),
     ("Hosted services ($^\\dagger$time of the API round trip)", [("jev114", "Jev (jev-1.14.0)"), ("geminidec1", "Gemini Decision 1"), ("gpt6luna", "OpenAI Decisions (gpt-6-luna)")])]
R = []
for i, (h, arms) in enumerate(G):
    R.append(("" if i == 0 else "\\midrule") + f"\\multicolumn{{13}}{{@{{}}l}}{{\\textit{{{h}}}}}\\\\")
    R += [row(a, n) for a, n in arms]
tex = r"""\begin{table*}[t]\centering
\caption{All ChoiceLadder metrics: means over the four Tier~2 sets of accuracy and macro-F1 (\%), NLL, Brier score and ECE as shipped, and ECE and NLL after temperature scaling (T); the flip rate under reordered options, averaged over the eight sets (\%); the share of answers changed by the label-name swap on SST-5 and on BRIGHTER (\%); and the median and 95th-percentile time per decision over all eight sets (ms). Generation returns no probabilities and ran without the option-order and swap tests (--)}\label{tab:full}
\footnotesize\setlength{\tabcolsep}{2.7pt}\renewcommand{\arraystretch}{1.05}
\begin{tabularx}{\textwidth}{@{}X r r r r r r r r r r r r@{}}\toprule
\dmhead Model & Acc & Macro-F1 & NLL & Brier & ECE & ECE & NLL & Flips & \multicolumn{2}{c}{Swap} & \multicolumn{2}{c@{}}{ms}\\
\dmhead & & & & & & (T) & (T) & & SST-5 & BRIGHTER & median & p95\\\midrule
""" + "\n".join(R) + r"""
\bottomrule\end{tabularx}
\end{table*}"""
open(f"{H}/../tex/tables/tab_full.tex", "w").write(tex + "\n"); print(tex)
