"""Corpus signal for the DM survey: outcome vs strongest baseline by study type and hygiene. Reads lit/extract/*.json."""
import json, glob, os, collections as C
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lit"))
R = [json.load(open(f)) for f in sorted(glob.glob("extract/*.json"))]
dm = [r for r in R if r.get("is_decision_model_study") is True]
out = []
def P(*a): out.append(" ".join(str(x) for x in a))
def dist(rs, label):
    c = C.Counter(r.get("outcome_vs_strongest_baseline", "?") for r in rs)
    comp = [r for r in rs if r.get("outcome_vs_strongest_baseline") not in ("no_comparison", None)]
    n = len(comp) or 1
    w = sum(r["outcome_vs_strongest_baseline"] == "decision_model_better" for r in comp)
    l = sum(r["outcome_vs_strongest_baseline"] == "decision_model_worse" for r in comp)
    P(f"{label:42s} n={len(rs):3d} compared={len(comp):3d} win={100*w/n:5.1f}% lose={100*l/n:5.1f}% | {dict(c)}")
P(f"extracts={len(R)} decision-model studies={len(dm)}")
P("\n## by doc_type")
for t, _ in C.Counter(r.get("doc_type") for r in dm).most_common(): dist([r for r in dm if r.get("doc_type") == t], t)
H = lambda r, k: r.get("evaluation_hygiene", {}).get(k)
P("\n## proposer (new_model|method) vs independent evaluator (evaluation_benchmark|audit_or_critique) vs attack")
dist([r for r in dm if r.get("doc_type") in ("new_model", "method")], "proposer")
dist([r for r in dm if r.get("doc_type") in ("evaluation_benchmark", "audit_or_critique")], "evaluator")
dist([r for r in dm if r.get("doc_type") == "attack_or_safety"], "attack_or_safety")
P("\n## hygiene splits")
for k in ["preregistered", "peer_reviewed", "vendor_affiliated", "code_or_data_released", "statistical_test_or_ci", "option_order_or_wording_test", "contamination_considered", "held_out_or_public_benchmark"]:
    for v in ["yes", "no"]: dist([r for r in dm if H(r, k) == v], f"{k}={v}")
P("\n## multiple runs")
single = [r for r in dm if str(H(r, "n_runs_or_seeds")).lower() in ("single", "1")]
dist(single, "single run"); dist([r for r in dm if r not in single and str(H(r, "n_runs_or_seeds")).lower() != "unclear"], "multi run")
P("\n## hygiene rates (yes share among DM studies)")
for k in ["preregistered", "peer_reviewed", "vendor_affiliated", "code_or_data_released", "statistical_test_or_ci", "option_order_or_wording_test", "contamination_considered"]:
    P(f"{k:32s} {100*sum(H(r,k)=='yes' for r in dm)/len(dm):5.1f}%")
for k in ["calibration_ece_brier", "latency", "cost", "selective_or_abstention"]:
    P(f"metric:{k:25s} {100*sum(r.get('metrics',{}).get(k)=='yes' for r in dm)/len(dm):5.1f}%")
P("\n## speed/cost vs accuracy"); P(dict(C.Counter(r.get("speed_cost_vs_accuracy") for r in dm)))
P("\n## access"); P(dict(C.Counter(m.get("access") for r in dm for m in r.get("decision_models", []))))
P("\n## top domains"); P(C.Counter(str(r.get("domain")).split(",")[0].strip().lower() for r in dm).most_common(15))
P("\n## top failure modes (raw strings, lowercased first 50 chars)")
P(C.Counter(f.lower()[:50] for r in dm for f in r.get("failure_modes_found", [])).most_common(25))
P("\n## models named"); P(C.Counter(m.get("name","").split()[0] for r in dm for m in r.get("decision_models", [])).most_common(20))
P("\n## dates"); P(sorted(C.Counter(str(r.get("date",""))[:7] for r in dm).items()))
txt = "\n".join(out); print(txt); open("../analysis/signal.txt", "w").write(txt)
