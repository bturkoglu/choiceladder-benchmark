"""Sensitivity of the builder / independent gap to the human coder's outcome labels (stratified hand-check sample).
Same definitions as evidence.py: role = builder if the study tests its own model (own_model yes/mixed), independent otherwise,
attack_or_safety documents excluded; denominator = studies with a comparison. The sample was stratified by document-type group
x LLM outcome, so each sampled study is weighted by N_stratum / n_stratum (post-stratification); 95% intervals by a stratified
bootstrap (2,000 resamples). The worked example P001 is excluded.
usage: handcheck_reweight.py <returned kodlama.xlsx>  -> analysis/handcheck_reweight.json"""
import json, glob, os, sys, random, collections as C, openpyxl
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit")
key = json.load(open(f"{H}/handcheck_key.json")); samp = {v["key"] for v in key.values()}
dd = json.load(open(f"{H}/dedup.json")); drop = {k for g in dd["groups"] for k in g["others"]} | set(dd["artifacts_only"])
later = {r["key"].replace("/", "_") for r in json.load(open(f"{L}/included.json")) if r.get("batch")}   # added after the sample was drawn
E = {}
for f in glob.glob(f"{L}/extract/*.json"):
    r = json.load(open(f))
    if r.get("is_decision_model_study") is True and r["key"] not in drop and r.get("evidence_level") != "abstract_only" and os.path.exists(f"{L}/pdfs/{r['key']}.pdf"):
        if r["key"] not in later: E[r["key"]] = r
grp = lambda d: {"new_model": "builder", "method": "builder", "evaluation_benchmark": "evaluator", "audit_or_critique": "evaluator"}.get(d, "other")
ws = openpyxl.load_workbook(sys.argv[1])["2_Kodlama"]; head = [c.value for c in ws[1]]
Hm = {r[0].value: dict(zip(head, [c.value for c in r])) for r in ws.iter_rows(min_row=2) if r[0].value}
OUT = {"daha iyi": "decision_model_better", "karışık": "mixed", "eşit": "tied", "daha kötü": "decision_model_worse", "karşılaştırma yok": "no_comparison"}
OWN = {"kendi modeli": "yes", "başkasının modeli": "no", "ikisi de": "mixed"}
S = C.defaultdict(list)
for pid, k in key.items():
    if k.get("example_excluded_from_kappa"): continue
    c2 = json.load(open(f"{H}/code2/{k['key']}.json")) if os.path.exists(f"{H}/code2/{k['key']}.json") else {}
    S[(k["role"], k["outcome"])].append(dict(doc=k["doc_type"], own_llm=c2.get("own_model"), own_h=OWN.get(Hm[pid]["S2 Kimin modeli"]),
                                               out_llm=k["outcome"], out_h=OUT.get(Hm[pid]["S4 Sonuç"])))
def est(S, N, own, out):
    num = C.Counter(); den = C.Counter()
    for h, xs in S.items():
        w = N[h] / len(xs)
        for x in xs:
            if x["doc"] == "attack_or_safety" or x[out] in (None, "no_comparison", "unclear"): continue
            g = "builder" if x[own] in ("yes", "mixed") else "independent"; den[g] += w
            num[(g, "better")] += w * (x[out] == "decision_model_better"); num[(g, "worse")] += w * (x[out] == "decision_model_worse")
    return {f"{g}_{o}": 100 * num[(g, o)] / den[g] for g in ("builder", "independent") for o in ("better", "worse") if den[g]}
def run(N):
    res = {}
    for name, own, out in (("llm_role_llm_outcome", "own_llm", "out_llm"), ("llm_role_human_outcome", "own_llm", "out_h"), ("human_role_human_outcome", "own_h", "out_h")):
        p = est(S, N, own, out); rng = random.Random(1); B = C.defaultdict(list)
        for _ in range(2000):
            Sb = {h: [rng.choice(xs) for _ in xs] for h, xs in S.items()}
            for k, v in est(Sb, N, own, out).items(): B[k].append(v)
        res[name] = {k: dict(pct=round(v, 1), ci=[round(sorted(B[k])[49], 1), round(sorted(B[k])[1949], 1)]) for k, v in p.items()}
    return res
# sampling frame: the corpus as it stood when the sample was drawn (full-text studies of the 23 Nov corpus)
N = C.Counter((grp(r.get("doc_type")), r.get("outcome_vs_strongest_baseline")) for r in E.values())
res = run(N); res["n_sample"] = sum(len(v) for v in S.values()); res["strata"] = {f"{a}|{b}": [len(S[(a, b)]), N[(a, b)]] for a, b in S}
json.dump(res, open(f"{H}/handcheck_reweight.json", "w"), indent=1)
for name in ("llm_role_llm_outcome", "llm_role_human_outcome", "human_role_human_outcome"):
    r = res[name]; print(f"{name:26s} " + "  ".join(f"{k} {v['pct']} {v['ci']}" for k, v in r.items()))
