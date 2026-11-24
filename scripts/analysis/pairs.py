"""Matched comparisons from analysis/numx: same model family + benchmark + metric + setting.
A: self-reported (authors built it) vs reported by others. B: a model reported as a BASELINE in builder studies of
another model vs the same model in independent evaluations. Writes analysis/pairs.json and pairs.txt."""
import json, glob, os, re, csv, statistics as st, collections as CC, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit")
S = {r["key"]: r for r in csv.DictReader(open(f"{H}/studies.csv"))}
def norm(s):
    s = unicodedata.normalize("NFKC", s or ""); s = re.sub(r"-\s*\n\s*", "", s)
    return re.sub(r"\s+", "", s).lower()
B = {"banking77": "BANKING77", "jevbench": "JevBench", "clinc150": "CLINC150", "massive": "MASSIVE", "mmlupro": "MMLU-Pro", "mmlu": "MMLU",
     "agnews": "AG News", "boolq": "BoolQ", "arcchallenge": "ARC-Challenge", "sst5": "SST-5", "alfworld": "ALFWorld", "medqa": "MedQA",
     "gpqadiamond": "GPQA Diamond", "pubmedqa": "PubMedQA", "bfcl": "BFCL"}
R = []; dropped = CC.Counter()  # metric/setting "other" buckets are dropped below
for f in glob.glob(f"{H}/numx/*.json"):
    d = json.load(open(f)); k = d["key"]; s = S.get(k)
    if not s: continue
    T = norm(open(f"{L}/pages/{k}.txt", errors="ignore").read())
    for r in d.get("results", []):
        try: v = float(r["value"])
        except Exception: dropped["value"] += 1; continue
        q = r.get("quote", "")
        if not q or norm(q) not in T: dropped["quote_unverified"] += 1; continue
        b = B.get(re.sub(r"[^a-z0-9]", "", str(r.get("benchmark", "")).lower()))
        if not b: dropped["benchmark"] += 1; continue
        if v <= 1.0: v *= 100
        met = "accuracy" if str(r.get("metric", "")).startswith("acc") else ("macro_f1" if "f1" in str(r.get("metric", "")) else "other")
        fam = r.get("family"); own = bool(r.get("authors_built_it")); mname = str(r.get("model", "")).strip().lower()
        if own and not (fam in ("laya", "kev", "clef", "openjev", "clm", "cloudflare") and mname.startswith(fam)): fam = "own"
        if met == "other" or r.get("setting") not in ("zero_shot", "few_shot", "fine_tuned_on_task"): dropped["other_metric_or_setting"] += 1; continue
        R.append(dict(key=k, role=s["role"], fam=fam, own=own, bench=b, metric=met,
                      setting=r.get("setting"), subset=str(r.get("subset", "")).lower(), value=v, model=r.get("model")))
out = dict(n_results=len(R), dropped=dict(dropped), n_studies=len({r["key"] for r in R}))
T = [f"verified numeric results {len(R)} from {out['n_studies']} studies; dropped {dict(dropped)}"]
cell = lambda r: (r["fam"], r["bench"], r["metric"], r["setting"])
# per study, one value per cell (median) to avoid counting many rows of one paper
def per_study(rows):
    g = CC.defaultdict(list)
    for r in rows: g[(cell(r), r["key"])].append(r["value"])
    return {k: st.median(v) for k, v in g.items()}
# A: self-reported vs others
self_ = per_study([r for r in R if r["own"] and r["fam"] != "own"]); oth = per_study([r for r in R if not r["own"]])
A = []
for c in {k[0] for k in self_}:
    a = [v for (cc, _), v in self_.items() if cc == c]; b = [v for (cc, _), v in oth.items() if cc == c]
    if a and b: A.append(dict(cell=c, self_n=len(a), self_med=round(st.median(a), 1), other_n=len(b), other_med=round(st.median(b), 1), diff=round(st.median(a) - st.median(b), 1)))
out["A_self_vs_others"] = A; T.append("\nA. self-reported vs others (family, benchmark, metric, setting): " + str(len(A)) + " cells")
for a in sorted(A, key=lambda x: -x["self_n"] - x["other_n"]): T.append(f"  {a['cell']}: self {a['self_med']} (n={a['self_n']}) vs others {a['other_med']} (n={a['other_n']}) diff {a['diff']}")
# B: model as baseline in builder studies of another model vs independent evaluations
bl = per_study([r for r in R if not r["own"] and r["role"] == "builder" and r["fam"] != "own"])
ind = per_study([r for r in R if not r["own"] and r["role"] == "independent" and r["fam"] != "own"])
Bc = []
for c in {k[0] for k in bl}:
    a = [v for (cc, _), v in bl.items() if cc == c]; b = [v for (cc, _), v in ind.items() if cc == c]
    if a and b: Bc.append(dict(cell=c, baseline_n=len(a), baseline_med=round(st.median(a), 1), indep_n=len(b), indep_med=round(st.median(b), 1), diff=round(st.median(a) - st.median(b), 1)))
out["B_baseline_vs_independent"] = Bc; T.append(f"\nB. same model as a baseline in builder studies vs in independent studies: {len(Bc)} cells")
for a in sorted(Bc, key=lambda x: -x["baseline_n"] - x["indep_n"]): T.append(f"  {a['cell']}: as baseline {a['baseline_med']} (n={a['baseline_n']}) vs independent {a['indep_med']} (n={a['indep_n']}) diff {a['diff']}")
for name, L_ in [("A", A), ("B", Bc)]:
    if L_:
        ds = [x["diff"] for x in L_]; out[f"{name}_summary"] = dict(cells=len(ds), median_diff=round(st.median(ds), 1), positive=sum(d > 0 for d in ds), negative=sum(d < 0 for d in ds), zero=sum(d == 0 for d in ds), iqr=[round(sorted(ds)[len(ds)//4],1), round(sorted(ds)[3*len(ds)//4],1)], families=sorted({x["cell"][0] for x in L_}))
        T.append(f"{name} summary: {out[f'{name}_summary']}")
json.dump(out, open(f"{H}/pairs.json", "w"), indent=1, default=str); open(f"{H}/pairs.txt", "w").write("\n".join(T)); print("\n".join(T))
