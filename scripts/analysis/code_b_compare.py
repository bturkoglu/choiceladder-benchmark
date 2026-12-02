"""Pre-specified comparison of coder A (Claude Opus, lit/extract + code2) and the second coder (protocol Amendments 2-3 and
note): usage code_b_compare.py [c|b]; "c" = Gemini 4 Neon (complete, default), "b" = GPT-6 Astra (37 studies). In the output
the second coder is labelled "B". Reads analysis/studies.csv (coder A, full text) and analysis/code_b/*.json. Writes code_<c|b>_compare.json/.txt.
Attack/safety studies are excluded by doc_type (from the extraction) for both coders; denominator = compared studies."""
import json, glob, os, re, math, random, collections as CC
import pandas as pd, numpy as np, sys
import statsmodels.formula.api as smf
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit")
A = pd.read_csv(f"{H}/studies.csv"); A = A[A.full == True].set_index("key")
CB = sys.argv[1] if len(sys.argv) > 1 else "c"          # second coder: "c" = Gemini 4 Neon (complete), "b" = GPT-6 Astra (37 studies)
load = lambda d: {json.load(open(f))["key"]: json.load(open(f)) for f in glob.glob(f"{H}/code_{d}/*.json") if not os.path.basename(f).startswith("_")}
B = load(CB); B0 = load("b") if CB == "c" else {}
frame = json.load(open(f"{H}/code_b_frame.json"))["keys"]
T = []; R = {}
def P(s=""): T.append(str(s)); print(s)
P(f"frame {len(frame)}  coder B labels {sum(k in B for k in frame)}  missing {[k for k in frame if k not in B][:10]}")
D = A.loc[[k for k in frame if k in B]].copy()
D["own_b"] = [B[k]["own_model"] for k in D.index]; D["out_b"] = [B[k]["outcome_vs_strongest_baseline"] for k in D.index]
D["base_b"] = [B[k]["strongest_baseline_class"] for k in D.index]
D["out_a"] = D.outcome; D["own_a"] = D.own
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; ca, cb = CC.Counter(a), CC.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return dict(kappa=round((po - pe) / (1 - pe), 3), agree_pct=round(100 * po, 1), n=n)
three = lambda x: {"decision_model_better": "better", "decision_model_worse": "worse"}.get(x, "other")
NA = D[D.doc_type != "attack_or_safety"]
R["agreement"] = {"outcome_5": kappa(list(NA.out_a), list(NA.out_b)),
                  "outcome_3": kappa([three(x) for x in NA.out_a], [three(x) for x in NA.out_b]),
                  "compared_vs_not": kappa([x not in ("no_comparison", "unclear") for x in NA.out_a], [x != "no_comparison" for x in NA.out_b]),
                  "own_model": kappa(list(NA.own_a), list(NA.own_b)),
                  "builder_vs_not": kappa([x in ("yes", "mixed") for x in NA.own_a], [x in ("yes", "mixed") for x in NA.own_b]),
                  "baseline_class": kappa(list(NA.base), list(NA.base_b))}
P("# agreement A vs B (full text, non-attack)")
for k, v in R["agreement"].items(): P(f"  {k:18s} {v}")
P("  outcome crosstab (rows A, cols B):"); ct = pd.crosstab(NA.out_a, NA.out_b); P(ct.to_string()); R["crosstab_outcome"] = ct.to_dict()
opp = NA[((NA.out_a == "decision_model_better") & (NA.out_b == "decision_model_worse")) | ((NA.out_a == "decision_model_worse") & (NA.out_b == "decision_model_better"))]
R["opposite_labels"] = list(opp.index); P(f"  opposite labels (better vs worse): {len(opp)}")

def table(df, own, out):
    d = df.assign(role=np.where(df[own].isin(["yes", "mixed"]), "builder", "independent"), o=df[out])
    d = d[~d.o.isin(["no_comparison", "unclear"]) & d.o.notna()]
    res = {}
    for r in ["builder", "independent"]:
        x = d[d.role == r]; n = len(x)
        res[r] = dict(n=n, better_pct=round(100 * (x.o == "decision_model_better").mean(), 1), worse_pct=round(100 * (x.o == "decision_model_worse").mean(), 1))
    rng = random.Random(20261201); diffs = []
    b = d[d.role == "builder"].o.tolist(); i = d[d.role == "independent"].o.tolist()
    for _ in range(2000):
        bb = [rng.choice(b) for _ in b]; ii = [rng.choice(i) for _ in i]
        diffs.append(100 * (bb.count("decision_model_better") / len(bb) - ii.count("decision_model_better") / len(ii)))
    diffs.sort(); res["diff_better_pp"] = [round(res["builder"]["better_pct"] - res["independent"]["better_pct"], 1), round(diffs[50], 1), round(diffs[1949], 1)]
    wd = []
    for _ in range(2000):
        bb = [rng.choice(b) for _ in b]; ii = [rng.choice(i) for _ in i]
        wd.append(100 * (bb.count("decision_model_worse") / len(bb) - ii.count("decision_model_worse") / len(ii)))
    wd.sort(); res["diff_worse_pp"] = [round(res["builder"]["worse_pct"] - res["independent"]["worse_pct"], 1), round(wd[50], 1), round(wd[1949], 1)]
    return res, d
P("\n# main table per coder (full text, non-attack, denominator = compared); diff = builder - independent, bootstrap 95%")
R["main"] = {}
for lbl, own, out, df in [("A", "own_a", "out_a", NA), ("B", "own_b", "out_b", NA), ("A role + B outcome", "own_a", "out_b", NA),
                          ("agreed (role and outcome)", "own_a", "out_a",
                           NA[(NA.out_a == NA.out_b) & (NA.own_a.isin(["yes", "mixed"]) == NA.own_b.isin(["yes", "mixed"]))])]:
    res, _ = table(df, own, out); R["main"][lbl] = res; P(f"  {lbl:28s} {res}")

P("\n# adjusted logistic model (same covariates as evidence.py), coder B labels")
def reg(df, own, out, base):
    d = df.assign(role=np.where(df[own].isin(["yes", "mixed"]), "builder", "independent"), o=df[out], b_=df[base])
    d = d[~d.o.isin(["no_comparison", "unclear"]) & d.o.notna()].copy()
    d["y"] = (d.o == "decision_model_better").astype(int); d["yl"] = (d.o == "decision_model_worse").astype(int); d["builder"] = (d.role == "builder").astype(int)
    d["base3"] = d.b_.where(d.b_.isin(["generative_llm", "finetuned_encoder_or_classifier", "other_decision_model"]), "other_base")
    for c in ["stat", "prereg", "order_test"]: d[c] = d[c].astype(int)
    d["closed"] = (d.access == "closed_api").astype(int)
    d["month"] = d.date.astype(str).str[:7].where(d.date.astype(str).str[:7].isin(["2026-09", "2026-10", "2026-11"]), "unk")
    fa = d.first_author.astype(object).where(d.first_author.notna(), pd.Series(d.index.astype(str), index=d.index)); g = pd.factorize(fa)[0]; out_ = {}   # studies without a first author form their own cluster
    for y in ["y", "yl"]:
        m = smf.logit(f"{y} ~ builder + C(base3) + stat + prereg + order_test + closed + C(month)", d).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g})
        ci = m.conf_int().loc["builder"]
        out_[{"y": "better", "yl": "worse"}[y]] = [round(float(np.exp(m.params["builder"])), 2), round(float(np.exp(ci[0])), 2), round(float(np.exp(ci[1])), 2), round(float(m.pvalues["builder"]), 4), int(m.nobs)]
    return out_
R["regression"] = {}
for lbl, own, out, base in [("A", "own_a", "out_a", "base"), ("B", "own_b", "out_b", "base_b")]:
    try: R["regression"][lbl] = reg(NA, own, out, base); P(f"  {lbl}: builder OR [OR, lo, hi, p, n] {R['regression'][lbl]}")
    except Exception as ex: P(f"  {lbl} failed: {ex}")

P("\n# coder B quotes checked against the page text (whitespace and case normalised)")
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[‐-―\-]", "-", s or "")).strip().lower()
q = [(k, B[k]["outcome_quote"]) for k in D.index if B[k].get("outcome_quote")]
hit = sum(norm(s) in norm(open(f"{L}/pages/{k}.txt", errors="ignore").read()) for k, s in q)
R["quotes"] = dict(n=len(q), exact=hit, pct=round(100 * hit / len(q), 1) if q else None); P(f"  {R['quotes']}")
gap_b = R["main"]["B"]["diff_better_pp"]
R["rule"] = "second-coder interval excludes zero" if gap_b[1] > 0 else "second-coder interval includes zero -> association is coder-dependent (Amendment 2 reporting rule)"
P(f"\nreporting rule: {R['rule']}")
def fleiss(labs):                                         # labs: list of per-study label lists (same number of raters)
    cats = sorted({x for l in labs for x in l}); n = len(labs[0]); N_ = len(labs)
    pj = [sum(l.count(c) for l in labs) / (N_ * n) for c in cats]
    Pi = [(sum(l.count(c) ** 2 for c in cats) - n) / (n * (n - 1)) for l in labs]
    pb, pe = sum(Pi) / N_, sum(p * p for p in pj); return round((pb - pe) / (1 - pe), 3) if pe < 1 else 1.0
if B0:
    S = [k for k in NA.index if k in B0]
    if S:
        o3 = [[NA.loc[k, "out_a"], B0[k]["outcome_vs_strongest_baseline"], B[k]["outcome_vs_strongest_baseline"]] for k in S]
        r3 = [[NA.loc[k, "own_a"] in ("yes", "mixed"), B0[k]["own_model"] in ("yes", "mixed"), B[k]["own_model"] in ("yes", "mixed")] for k in S]
        R["three_coder_subset"] = dict(n=len(S), fleiss_outcome_5=fleiss(o3), fleiss_outcome_3=fleiss([[three(x) for x in l] for l in o3]),
            fleiss_builder=fleiss(r3), all_three_agree_outcome=sum(len(set(l)) == 1 for l in o3),
            pairwise_outcome={"A-B": kappa([l[0] for l in o3], [l[1] for l in o3]), "A-C": kappa([l[0] for l in o3], [l[2] for l in o3]),
                              "B-C": kappa([l[1] for l in o3], [l[2] for l in o3])})
        P(f"\n# three coders on the subset coded by GPT-6 Astra (non-attack): {R['three_coder_subset']}")
R["second_coder"] = {"c": "gemini-4-neon-medium (agy)", "b": "gpt-6-astra (codex exec)"}[CB]
json.dump(R, open(f"{H}/code_{CB}_compare.json", "w"), indent=1, default=str); open(f"{H}/code_{CB}_compare.txt", "w").write("\n".join(T) + "\n")
