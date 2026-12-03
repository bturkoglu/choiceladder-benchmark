"""LaTeX tables I-VIII -> tex/tables/*.tex. Data tables are generated from analysis/*.json; II and VIII are hand-written."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(H, "..", "analysis"); O = f"{H}/tables"; os.makedirs(O, exist_ok=True)
N = json.load(open(f"{A}/numbers.json")); T = json.load(open(f"{A}/tables.json")); C = json.load(open(f"{A}/census.json"))
def esc(s): return str(s).replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")
def W(name, s): open(f"{O}/{name}.tex", "w").write(s.strip() + "\n")
cs = N["corpus"]
# ---- Table I: prior syntheses
W("tab_prior", r"""
\begin{table*}[t]\centering\caption{Earlier syntheses of LLM decision models and how this survey differs}\label{tab:prior}
\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.12}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\textwidth}{@{}l l l l X@{}}\toprule
\dmhead Work & Where & Date & Scope & Main contribution\\\midrule
Tang \& Zheng \cite{c_ax260932160} & arXiv & 26 Sep 2026 & 28 papers (19--24 Sep) & Early evidence audit and a 14-item evaluation checklist\\
Leo \cite{prior_luo} & GitHub & from 23 Sep 2026 & living list & Evidence list on calibration, selective control and open implementations\\
Roitman \cite{c_ax261033775} & arXiv & 29 Oct 2026 & ``over 118 papers'' & Guide to System 1 models for practitioners\\
Rafe \& Das \cite{prior_rafe} & web & 29 Oct 2026 & 248 studies & Risk-of-bias grades, verbatim-anchored values, implementation census\\
Sun \cite{c_1020944preprints2026110760v1} & Preprints.org & 6 Nov 2026 & 129 studies & Survey of typed decision models, from Jev to open decision LLMs\\
Gao et al. \cite{c_1020944preprints2026112129v1} & Preprints.org & 20 Nov 2026 & 260 references & Decision models as parts of agent and decision systems\\
Chen et al. \cite{prior_chen} & SIGKDD Explor. & 2026 (accepted) & -- & Prior research, adaptation costs and evidence of System One models\\\midrule
\rowcolor{cHi}\textbf{This article} & arXiv & cut-off 30 Nov 2026 & """ + f"{cs['studies']} studies ({cs['full_text']} full text)" + r""" & Outcome against the strongest baseline each study tested, coded by two LLMs from different families; who reports wins; independent benchmark of 5 open models and 3 hosted services on fresh data; coded corpus public\\\bottomrule
\end{tabularx}\end{table*}""")
# ---- Table II: neighbours (hand-written, conceptual)
W("tab_neighbours", r"""
\begin{table*}[t]\centering\caption{LLM decision models and neighbouring approaches. Calibration and cost depend on the implementation; the entries give the usual case}\label{tab:neighbours}
\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.12}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\textwidth}{@{}l X X l X@{}}\toprule
\dmhead Approach & Input & Output & Passes & Main difference from a decision model\\\midrule
\textbf{LLM decision model} & Text (or image, state) plus caller-defined options or questions & One probability per option, no free text & Usually one & --\\
Generative LLM \cite{bg_gpt3} & Prompt & Free text, parsed into a label & Many (one per token) & Writes text that must be parsed; option probabilities are not returned directly\\
LLM with label log-probabilities \cite{bg_pet,bg_calibrate} & Prompt with label words & Next-token scores of the label words & One & Uses next-token scores without decision-format training; also sensitive to label words and order \cite{bg_order1,bg_order2}\\
Fine-tuned classifier \cite{bg_bert} & Text & Probabilities over a fixed label set & One & Usually predicts a label set fixed during training\\
LLM-as-a-judge \cite{bg_judge} & Answer(s) and a rubric & Verdict or score, often with a rationale & Many & Generative; a decision model can be used as a judge without writing a rationale\\
Reward model \cite{bg_instructgpt} & Prompt and response & One scalar score & One & Scores responses against a learned objective rather than caller-defined options\\
Guard model \cite{bg_llamaguard} & Prompt or response & Safe/unsafe plus categories & Usually generative & Fixed safety taxonomy; a decision model takes the policy as input\\
LLM router \cite{bg_routellm} & Query & Which model to call & One & Fixed set of models as options; a decision model is general-purpose\\\bottomrule
\end{tabularx}\end{table*}""")
# ---- Table III: census
fam = "\n".join(f"{esc(f['family'])} & {esc(f['access'])} & {f['studies']} & {f['independent']} \\\\" for f in C["families"])
NEWM = [("Laya (English)", "c_1020944preprints2026110781v1", "421M", "ModernBERT-large", "decision head", "RL"),
        ("GLiDE V1.2", "c_ax261126509", "27B", "Qwen3.8-27B", "decision head", "distillation"),
        ("Drex Max", "c_ax261107854", "27B", "Qwen3.8-27B", "decision head", "fine-tune + RL"),
        ("Zuse", "c_ax261106238", "27B", "Qwen3.8-27B", "decision head", "fine-tune"),
        ("Jeva", "c_ax261018773", "4B + head", "Qwen3.5-4B", "decision head", "fine-tune"),
        ("RubriX", "c_ax261034875", "8B", "Qwen3-8B", "non-autoregr.", "fine-tune"),
        ("LEV", "c_ax261020951", "1.4B--3B", "Ouro-1.4B", "looped", "fine-tune"),
        ("Cogent-Nano", "c_1017613vq50q4kz38", "12.5M non-emb.", "Ettin reranker", "decision head", "fine-tune")]
newm = "\n".join(f"{m} \\cite{{{c}}} & {sz} & {b} & {ro} & {tr} \\\\" for m, c, sz, b, ro, tr in NEWM)
W("tab_census", r"""
\begin{table}[t]\centering\caption{Model census as of 30 November 2026. (a) Model families by number of studies that use them (Indep.: studies whose authors built no decision model of their own). (b) Selected new open models, as described in their own papers}\label{tab:census}
\scriptsize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.08}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\columnwidth}{@{}X l r r@{}}\toprule
\multicolumn{4}{@{}l}{\textit{(a) Model families}}\\
\dmhead Family & Access & Studies & Indep.\\\midrule
""" + fam + r"""
\bottomrule\end{tabularx}\\[4pt]
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\columnwidth}{@{}X l l l l@{}}\toprule
\multicolumn{5}{@{}l}{\textit{(b) Selected new open models}}\\
\dmhead Model & Size & Base & Readout & Training\\\midrule
""" + newm + r"""
\bottomrule\end{tabularx}\end{table}""")
# ---- Table IV: applications
ap = "\n".join(f"{esc(a['area'])} & {a['studies']} & {esc(a['base'])} & {a['n']} & " + (f"\\dmobar{{{a['better']}}}{{{a['mid']}}}{{{a['worse']}}}\\ {a['better']}/{a['mid']}/{a['worse']}" if a['n'] >= 10 else "--") + " \\\\" for a in T["applications"])
W("tab_apps", r"""
\begin{table*}[t]\centering\caption{Application areas. Outcome: share of full-text studies with a comparison in which the decision model was better / mixed or tied / worse than the strongest baseline the study tested (shown when at least 10 studies compared; attack studies excluded)}\label{tab:apps}
\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.1}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\textwidth}{@{}X r l r l@{}}\toprule
\dmhead Area & Studies & Usual strongest baseline & Compared & Better / mixed or tied / worse (\%)\\\midrule
""" + ap + r"""
\bottomrule\end{tabularx}\end{table*}""")
# ---- Table V: benchmarks
bm = "\n".join(f"{esc(b['name'])} & {b['studies']} & {b['builder']} & {b['independent']} & {b['studies']-b['builder']-b['independent']} \\\\" for b in T["benchmarks"] if b["studies"] >= 12)
W("tab_bench", r"""
\begin{table}[t]\centering\caption{Public benchmarks used by at least 12 studies: number of studies and how many came from model builders, independent evaluators or attack studies}\label{tab:bench}
\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.08}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\columnwidth}{@{}X r r r r@{}}\toprule
\dmhead Benchmark & Studies & Builders & Indep. & Attack\\\midrule
""" + bm + r"""
\bottomrule\end{tabularx}\end{table}""")
# ---- Table VI: DM-10 checklist with current practice
care = {c["check"]: c for c in T["care"]}
def cc(lab): c = care[lab]; return f"\\dmpbar{{{c['pct']}}}\\ {c['pct']} & {c['builder']} & {c['independent']}"
DM10 = [("Name the model and version, and the date of every API call", None),
        ("Compare with an LLM of similar size read by option probabilities and answering in text (and a fine-tuned classifier when labels exist)", "\\dmpbar{{{all}}}\\ {all} & {builder} & {independent}".format(**{k: v["pct"] for k, v in json.load(open(f"{A}/extra.json"))["logprob_baseline_run"].items()})),
        ("Use test data that played no part in model development; state who owns the benchmark", cc("Held-out or public test data")),
        ("Report uncertainty: confidence intervals and a statistical test", cc("Statistical test or confidence interval")),
        ("Measure calibration (ECE or Brier) on held-out and shifted data", cc("Calibration metric (ECE, Brier)")),
        ("Shuffle the options and reword the question; report how often the answer flips", cc("Option-order or wording test")),
        ("Swap label names while keeping their definitions", None),
        ("Report selective accuracy and test escalation against random escalation", cc("Abstention or selective accuracy")),
        ("Report latency under load and cost at stated prices", cc("Latency reported")),
        ("Release code, prompts and raw outputs; preregister confirmatory tests", cc("Code or data released"))]
rows = "\n".join(f"{i+1} & {esc(t)} & " + (v if v else "-- & -- & --") + r" \\" for i, (t, v) in enumerate(DM10))
W("tab_care", r"""
\begin{table*}[t]\centering\caption{DM-10: a minimum reporting checklist for decision-model studies, building on the 14 items of Tang and Zheng \cite{c_ax260932160}, with the share (\%) of """ + str(cs["full_text"]) + r""" full-text studies that report the item's basic coded indicator (overall, builders, independent studies; -- not coded), so full compliance is lower. Item 9 shows latency; cost is reported by """ + str(care["Cost reported"]["pct"]) + r"""\%. Item 10 shows code or data release; """ + str(care["Preregistered"]["pct"]) + r"""\% preregistered}\label{tab:care}
\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.1}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\textwidth}{@{}r X r r r@{}}\toprule
\dmhead \# & Item & All & Builders & Indep.\\\midrule
""" + rows + r"""
\bottomrule\end{tabularx}\end{table*}""")
# ---- Table VII: failure modes
HOW = {"miscalibration_overconfidence": "ECE/Brier on held-out data; reliability plot", "option_order_or_wording": "Shuffle options; paraphrase the question",
       "domain_shift_transfer": "Test on a new domain before use", "version_drift_reproducibility": "Log model version; rerun later",
       "input_length_or_context": "Vary input length; check truncation", "label_or_definition_sensitivity": "Swap label names, keep definitions",
       "ordinal_or_score_collapse": "Check use of the full scale", "prompt_injection_hijack": "Injected instructions in inputs",
       "adversarial_attack": "Perturbed inputs", "multilingual_drop": "Same test in other languages", "bias_fairness": "Compare groups"}
X = json.load(open(f"{A}/extra.json"))
COND = {"miscalibration_overconfidence": X["miscal_given_calib"], "option_order_or_wording": X["order_given_ordertest"]}
fl = "\n".join(f"{esc(f['failure'])} & {f['n']} & " + (f"\\dmpbar{{{round(100*COND[f['key']]['found']/COND[f['key']]['tested'])}}}\\ {COND[f['key']]['found']}/{COND[f['key']]['tested']}" if f['key'] in COND else "") + f" & {esc(HOW[f['key']])} \\\\" for f in T["failures"])
W("tab_fail", r"""
\begin{table}[t]\centering\caption{Failure modes reported in the corpus (Studies: all 704, including qualitative reports; a study can report several). Found/tested: full-text studies that found the failure among those that ran a formal calibration or option-order/wording test. Last column: a simple test}\label{tab:fail}
\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.08}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\columnwidth}{@{}X r r X@{}}\toprule
\dmhead Failure & Studies & Found/tested & How to test\\\midrule
""" + fl + r"""
\bottomrule\end{tabularx}\end{table}""")
# ---- Table VIII: practical guide (hand-written)
W("tab_guide", r"""
\begin{table}[t]\centering\caption{Should I use a decision model? A simple guide}\label{tab:guide}
\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.12}
\rowcolors{2}{white}{cStripe}\begin{tabularx}{\columnwidth}{@{}X >{\raggedright\arraybackslash}p{0.4\columnwidth}@{}}\toprule
\dmhead Situation & Suggestion\\\midrule
Fixed options, many calls, tight latency or cost budget & Decision model\\
Need a probability to set a threshold or to abstain & Decision model, after checking calibration\\
Hard or rare cases matter most & Cascade: decide when confident, escalate to an LLM or a person\\
Enough labelled data and a stable label set & Compare with a fine-tuned classifier first\\
Need a written reason or open-ended answer & Generative LLM\\
New domain, other language or ordinal scale & Test on own data first (Table~\ref{tab:fail})\\
Inputs may contain instructions (agents, web) & Add injection tests before use\\
Closed API in a long-running system & Pin and log the model version\\\bottomrule
\end{tabularx}\end{table}""")
print(sorted(os.listdir(O)))
