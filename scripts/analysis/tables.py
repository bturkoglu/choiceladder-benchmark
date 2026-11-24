"""Data for Tables IV (applications), V (benchmarks), VI (evaluation care), VII (failure modes).
Writes analysis/tables.md (preview) and analysis/tables.json. Run with dm-survey/.venv/bin/python after evidence.py."""
import json, os, ast, collections as CC
import pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
D = pd.read_csv(f"{H}/studies.csv")
for c in ["use", "fails", "bench", "bench_norm", "dec_types", "models"]: D[c] = D[c].apply(ast.literal_eval)
F = D[D.full]; N = json.load(open(f"{H}/numbers.json")); out = {}; md = []
DOM = {"agents_tools": "Agents and tool use", "general_benchmark": "General-purpose evaluation", "safety_security": "Safety and security",
       "clinical_biomed": "Clinical and biomedical", "language_nlp": "Language tasks (intent, sentiment, NLI)",
       "multimodal_vision_speech": "Vision, video and speech", "recsys_search": "Search and recommendation",
       "control_networks_timeseries": "Networks, control, time series", "finance_business": "Finance and business",
       "llm_eval_judge": "Judging LLM outputs", "review_screening_science": "Literature screening and science",
       "legal_public_sector": "Legal and public sector", "social_simulation": "Simulating survey respondents", "education": "Education", "other": "Other"}
BASE = {"generative_llm": "generative LLM", "finetuned_encoder_or_classifier": "fine-tuned classifier", "other_decision_model": "other decision model",
        "llm_logprob_readout": "LLM log-prob readout", "rules_or_majority": "rules", "embedding_or_knn": "embedding/kNN", "none": "none", "human": "human", "other": "other"}
# Table IV
md.append("## Table IV applications\n| Area | Studies | Most used public benchmarks | Usual strongest baseline | Better / mixed+tied / worse (%) | n compared |\n|---|---|---|---|---|---|")
rows = []
for d, g in sorted(D.groupby("domain"), key=lambda x: -len(x[1])):
    gf = g[g.full & (g.role != "attack") & g.compared]
    b = CC.Counter(x for l in g.bench for x in l).most_common(3)
    base = CC.Counter(g.base).most_common(1)[0][0]
    n = len(gf); w = 100 * gf.win.mean() if n else 0; l = 100 * gf.lose.mean() if n else 0
    rows.append(dict(area=DOM[d], studies=len(g), bench=[x for x, _ in b], base=BASE[base], better=round(w), mid=round(100 - w - l), worse=round(l), n=n))
    md.append(f"| {DOM[d]} | {len(g)} | {', '.join(x for x, _ in b)} | {BASE[base]} | {w:.0f} / {100-w-l:.0f} / {l:.0f} | {n} |")
out["applications"] = rows
# Table V benchmarks
md.append("\n## Table V benchmarks (studies using it)\n| Benchmark | Studies | Decision type | Builder / independent |\n|---|---|---|---|")
bn = CC.Counter(); disp = {}; roles = CC.defaultdict(CC.Counter)
for _, r in D.iterrows():
    for b, k in zip(r.bench, r.bench_norm if len(r.bench_norm) == len(r.bench) else [None] * len(r.bench)):
        import re; kk = re.sub(r"[^a-z0-9]", "", b.lower()); bn[kk] += 1; disp.setdefault(kk, b); roles[kk][r.role] += 1
out["benchmarks"] = []
for k, v in bn.most_common(20):
    out["benchmarks"].append(dict(name=disp[k], studies=v, builder=roles[k]["builder"], independent=roles[k]["independent"]))
    md.append(f"| {disp[k]} | {v} | | {roles[k]['builder']} / {roles[k]['independent']} |")
# Table VI evaluation care
md.append("\n## Table VI evaluation care (full text, n=%d)\n| Check | Studies | %% | Builder %% | Independent %% |\n|---|---|---|---|---|" % len(F))
CHK = [("heldout", "Held-out or public test data"), ("stat", "Statistical test or confidence interval"), ("latency", "Latency reported"),
       ("code", "Code or data released"), ("cost", "Cost reported"), ("order_test", "Option-order or wording test"),
       ("calib", "Calibration metric (ECE, Brier)"), ("contam", "Contamination considered"), ("selective", "Abstention or selective accuracy"),
       ("multirun", "More than one run or seed"), ("prereg", "Preregistered"), ("peer", "Peer reviewed")]
out["care"] = []
for c, lab in CHK:
    a = int(F[c].sum()); b = 100 * F[F.role == "builder"][c].mean(); i = 100 * F[F.role == "independent"][c].mean()
    out["care"].append(dict(check=lab, n=a, pct=round(100 * a / len(F)), builder=round(b), independent=round(i)))
    md.append(f"| {lab} | {a} | {100*a/len(F):.0f} | {b:.0f} | {i:.0f} |")
# Table VII failure modes
FM = {"miscalibration_overconfidence": "Miscalibration, overconfidence", "option_order_or_wording": "Option order or wording changes the answer",
      "domain_shift_transfer": "Drop on new domains or tasks", "version_drift_reproducibility": "API version drift, cannot reproduce",
      "input_length_or_context": "Long inputs, truncation", "label_or_definition_sensitivity": "Label names override definitions",
      "ordinal_or_score_collapse": "Ordinal and score questions collapse", "prompt_injection_hijack": "Prompt injection, action hijack",
      "adversarial_attack": "Adversarial inputs", "multilingual_drop": "Weaker in other languages", "bias_fairness": "Bias across groups"}
md.append("\n## Table VII failure modes\n| Failure | Studies reporting | Builder | Independent | Attack |\n|---|---|---|---|---|")
out["failures"] = []
for k, lab in FM.items():
    g = D[D.fails.apply(lambda l: k in l)]
    out["failures"].append(dict(key=k, failure=lab, n=len(g), builder=int((g.role == "builder").sum()), independent=int((g.role == "independent").sum()), attack=int((g.role == "attack").sum()),
                                examples=list(g.sort_values("date").key[:4])))
    md.append(f"| {lab} | {len(g)} | {(g.role=='builder').sum()} | {(g.role=='independent').sum()} | {(g.role=='attack').sum()} |")
json.dump(out, open(f"{H}/tables.json", "w"), indent=1); open(f"{H}/tables.md", "w").write("\n".join(md)); print("\n".join(md))
