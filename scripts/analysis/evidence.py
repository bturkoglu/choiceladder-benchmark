"""All numbers for the survey. Reads lit/extract + analysis/code2 + dedup.json. Writes analysis/numbers.json and a
readable analysis/numbers.txt. Run with dm-survey/.venv/bin/python."""
import json, glob, os, re, math, collections as CC
import pandas as pd, numpy as np
import statsmodels.formula.api as smf

H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit")
dd = json.load(open(f"{H}/dedup.json")); drop = {k for g in dd["groups"] for k in g["others"]} | set(dd["artifacts_only"]) | set(dd.get("prior_syntheses", []))
E = {json.load(open(f))["key"]: json.load(open(f)) for f in glob.glob(f"{L}/extract/*.json")}
K = {json.load(open(f))["key"]: json.load(open(f)) for f in glob.glob(f"{H}/code2/*.json")}
rows = []
for k, c in K.items():
    e = E[k]; h = e.get("evaluation_hygiene", {}); m = e.get("metrics", {})
    if k in drop or e.get("is_decision_model_study") is not True: continue
    out = e.get("outcome_vs_strongest_baseline")
    rows.append(dict(key=k, date=str(e.get("date", "")), title=e.get("title", ""), authors=e.get("authors", []),
        full=e.get("evidence_level") != "abstract_only", doc_type=e.get("doc_type"), outcome=out,
        speed=e.get("speed_cost_vs_accuracy"), readout=e.get("readout"), construction=e.get("construction"),
        dec_types=e.get("decision_type", []), own=c.get("own_model"), base=c.get("strongest_baseline_class"),
        domain=c.get("domain_cat"), use=c.get("use_pattern", []), fails=[f for f in c.get("failure_cats", []) if f != "other"],
        bench=sorted({re.sub(r"[^a-z0-9]", "", b.lower()): b for b in c.get("benchmarks", [])}.values()),
        bench_norm=sorted({re.sub(r"[^a-z0-9]", "", b.lower()) for b in c.get("benchmarks", [])}),
        access=c.get("access_main"), mixed_type=c.get("mixed_type"),
        models=[m.get("name", "") for m in e.get("decision_models", [])],
        prereg=h.get("preregistered") == "yes", stat=h.get("statistical_test_or_ci") == "yes",
        order_test=h.get("option_order_or_wording_test") == "yes", contam=h.get("contamination_considered") == "yes",
        code=h.get("code_or_data_released") == "yes", heldout=h.get("held_out_or_public_benchmark") == "yes",
        multirun=str(h.get("n_runs_or_seeds", "")).lower() not in ("single", "1", "unclear", ""),
        vendor=h.get("vendor_affiliated") == "yes", peer=h.get("peer_reviewed") == "yes",
        calib=m.get("calibration_ece_brier") == "yes", latency=m.get("latency") == "yes", cost=m.get("cost") == "yes",
        selective=m.get("selective_or_abstention") == "yes"))
D = pd.DataFrame(rows)
D["role"] = np.where(D.own.isin(["yes", "mixed"]), "builder", "independent")
D.loc[D.doc_type == "attack_or_safety", "role"] = "attack"
D["compared"] = ~D.outcome.isin(["no_comparison", "unclear", None])
D["win"] = D.outcome == "decision_model_better"; D["lose"] = D.outcome == "decision_model_worse"
D["first_author"] = D.authors.apply(lambda a: a[0].strip().lower() if a else "")
au = CC.Counter(a.strip().lower() for r in rows for a in r["authors"] if a.strip())
D["serial"] = D.authors.apply(lambda a: any(au[x.strip().lower()] >= 3 for x in a))
N = {}; T = []
def P(s=""): T.append(s)
def wilson(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(100 * (c - r) / d, 1), round(100 * (c + r) / d, 1))
def shares(df):
    c = df[df.compared]; n = len(c); o = CC.Counter(c.outcome)
    s = {k: o.get(v, 0) for k, v in [("better", "decision_model_better"), ("mixed", "mixed"), ("tied", "tied"), ("worse", "decision_model_worse")]}
    return dict(n_all=len(df), n=n, **s, **{f"{k}_pct": round(100 * v / n, 1) if n else None for k, v in s.items()},
                better_ci=wilson(s["better"], n), worse_ci=wilson(s["worse"], n))
def line(lbl, s): P(f"{lbl:44s} n={s['n']:3d}/{s['n_all']:3d}  better {s['better_pct']}% {s['better_ci']}  mixed {s['mixed_pct']}%  tied {s['tied_pct']}%  worse {s['worse_pct']}% {s['worse_ci']}")

F = D[D.full]  # primary analyses: full text only
_inc = json.load(open(f"{L}/included.json")); _gs = [json.load(open(f"{L}/gapcheck/{f}")) for f in ("gap_screen.json", "gap_screen_oa.json")]
# 602 = records screened in the first search (23 Nov, protocol); the gap check screened the rest (Amendment 1)
N["corpus"] = dict(candidates=602 + sum(len(g) for g in _gs), candidates_first=602, candidates_gap=[len(g) for g in _gs],
    included=len(_inc), included_by_batch=dict(CC.Counter(r.get("batch", "first") for r in _inc)),
    coded=sum(1 for r in _inc if r["key"].replace("/", "_") in E or r["key"] in E), dropped_dedup=len(drop), studies=len(D), full_text=int(D.full.sum()), abstract_only=int((~D.full).sum()))
P(f"studies {len(D)}  full text {int(D.full.sum())}  abstract-only {int((~D.full).sum())}")
P("\n# outcome by role (full text)")
N["by_role"] = {}
for r in ["builder", "independent", "attack"]: s = shares(F[F.role == r]); N["by_role"][r] = s; line(r, s)
N["overall"] = shares(F[F.role != "attack"]); line("all non-attack", N["overall"])
P("\n# sensitivity")
N["sens"] = {}
for lbl, df in [("incl. abstract-only", D), ("no serial authors", F[~F.serial]), ("doc_type role (builder=new_model|method)", None)]:
    if df is None:
        b = F[F.doc_type.isin(["new_model", "method"])]; i = F[F.doc_type.isin(["evaluation_benchmark", "audit_or_critique"])]
        N["sens"]["doctype_builder"] = shares(b); N["sens"]["doctype_evaluator"] = shares(i)
        line("doc_type builder", shares(b)); line("doc_type evaluator", shares(i)); continue
    for r in ["builder", "independent"]:
        s = shares(df[df.role == r]); N["sens"][f"{lbl}|{r}"] = s; line(f"{lbl} | {r}", s)
_qc = json.load(open(f"{H}/quotecheck2.json")); _hx = {k for k, v in _qc.items() if v.get("headline") == "exact"}
N["quote_check"] = dict(quotes=sum(v["total"] for v in _qc.values()), exact=sum(v["exact"] for v in _qc.values()),
    loose=sum(v["matched"] - v["exact"] for v in _qc.values()), unmatched=sum(v["total"] - v["matched"] for v in _qc.values()),
    studies_headline_not_exact=sorted(k for k in D.key if k not in _hx))
for r in ["builder", "independent"]:
    s = shares(F[(F.role == r) & F.key.isin(_hx)]); N["sens"][f"headline quote exact|{r}"] = s; line(f"headline quote exact | {r}", s)
P("\n# outcome by strongest baseline class (full text, non-attack)")
N["by_base"] = {}
for b, _ in CC.Counter(F.base).most_common():
    s = shares(F[(F.base == b) & (F.role != "attack")])
    if s["n"] >= 5: N["by_base"][b] = s; line(b, s)
P("\n# outcome by role within baseline class")
N["role_x_base"] = {}
for b in ["generative_llm", "finetuned_encoder_or_classifier", "other_decision_model", "llm_logprob_readout"]:
    for r in ["builder", "independent"]:
        s = shares(F[(F.base == b) & (F.role == r)]); N["role_x_base"][f"{b}|{r}"] = s; line(f"{b} | {r}", s)
P("\n# outcome by domain (full text, non-attack)")
N["by_domain"] = {}
for d_, _ in CC.Counter(F.domain).most_common():
    s = shares(F[(F.domain == d_) & (F.role != "attack")]); N["by_domain"][d_] = s; line(d_, s)
P("\n# hygiene and access splits (full text, non-attack)")
N["splits"] = {}
G = F[F.role != "attack"]
for col in ["stat", "prereg", "order_test", "contam", "multirun", "code", "vendor"]:
    for v in [True, False]:
        s = shares(G[G[col] == v]); N["splits"][f"{col}={v}"] = s; line(f"{col}={v}", s)
for a in ["open_weights", "closed_api", "both"]:
    for r in ["builder", "independent"]:
        s = shares(G[(G.access == a) & (G.role == r)]); N["splits"][f"access={a}|{r}"] = s; line(f"access={a} | {r}", s)
P("\n# mixed type"); N["mixed_type"] = dict(CC.Counter(G[G.outcome == "mixed"].mixed_type)); P(N["mixed_type"])
P("\n# speed/cost vs accuracy (full text)"); N["speed"] = dict(CC.Counter(F.speed)); P(N["speed"])
N["speed_by_role"] = {r: dict(CC.Counter(F[F.role == r].speed)) for r in ["builder", "independent"]}; P(N["speed_by_role"])
P("\n# regression: P(better) among compared, full text, non-attack; cluster by first author")
R_ = G[G.compared].copy(); R_["y"] = R_.win.astype(int); R_["builder"] = (R_.role == "builder").astype(int)
R_["base3"] = R_.base.where(R_.base.isin(["generative_llm", "finetuned_encoder_or_classifier", "other_decision_model"]), "other_base")
for c_ in ["stat", "prereg", "order_test"]: R_[c_] = R_[c_].astype(int)
R_["closed"] = (R_.access == "closed_api").astype(int)
R_["month"] = R_.date.str[:7].where(R_.date.str[:7].isin(["2026-09", "2026-10", "2026-11"]), "unk")
groups = pd.factorize(R_.first_author)[0]
N["regression"] = {}
for name, f in [("crude", "y ~ builder"), ("adjusted", "y ~ builder + C(base3) + stat + prereg + order_test + closed + C(month)")]:
    try:
        m = smf.logit(f, R_).fit(disp=0, cov_type="cluster", cov_kwds={"groups": groups})
        orr = {k: [round(float(np.exp(m.params[k])), 2), round(float(np.exp(m.conf_int().loc[k, 0])), 2), round(float(np.exp(m.conf_int().loc[k, 1])), 2), round(float(m.pvalues[k]), 4)] for k in m.params.index if k != "Intercept"}
        N["regression"][name] = dict(n=int(m.nobs), odds_ratios=orr); P(f"{name} n={int(m.nobs)}")
        for k, v in orr.items(): P(f"   {k:40s} OR {v[0]} [{v[1]}, {v[2]}] p={v[3]}")
    except Exception as ex: P(f"{name} failed: {ex}")
# same for P(worse)
R_["yl"] = R_.lose.astype(int)
try:
    m = smf.logit("yl ~ builder + C(base3) + stat + prereg + order_test + closed + C(month)", R_).fit(disp=0, cov_type="cluster", cov_kwds={"groups": groups})
    k = "builder"; N["regression"]["adjusted_worse_builder"] = [round(float(np.exp(m.params[k])), 2), round(float(np.exp(m.conf_int().loc[k, 0])), 2), round(float(np.exp(m.conf_int().loc[k, 1])), 2), round(float(m.pvalues[k]), 4)]
    P(f"adjusted P(worse): builder OR {N['regression']['adjusted_worse_builder']}")
except Exception as ex: P(f"worse model failed: {ex}")

P("\n# matched pairs: same benchmark used by a builder study and an independent study of the same model family")
def fam(names):
    s = " ".join(names).lower(); out = set()
    for f, p in [("jev", r"\bjev\b|typesafe"), ("laya", r"\blaya"), ("kev", r"\bkev"), ("clef", r"\bclef"), ("openai", r"openai"),
                 ("perplexity", r"perplexity|pplx|decider"), ("liquid", r"liquid"), ("microsoft", r"microsoft"), ("cloudflare", r"cloudflare"),
                 ("gemini", r"gemini decision|gemini-decision"), ("openjev", r"openjev"), ("clm", r"\bclm")]:
        if re.search(p, s): out.add(f)
    return out
D["fams"] = D.models.apply(fam)
pairs = []
for _, b in F[F.role == "builder"].iterrows():
    for _, i in F[F.role == "independent"].iterrows():
        common_b = set(b.bench_norm) & set(i.bench_norm); common_f = D.loc[b.name, "fams"] & D.loc[i.name, "fams"]
        if common_b and common_f: pairs.append(dict(builder=b.key, independent=i.key, bench=sorted(common_b), fam=sorted(common_f),
                                                     out_b=b.outcome, out_i=i.outcome))
N["matched_pairs"] = dict(n_pairs=len(pairs), n_builder_studies=len({p["builder"] for p in pairs}),
                          n_independent_studies=len({p["independent"] for p in pairs}),
                          benchmarks=CC.Counter(x for p in pairs for x in p["bench"]).most_common(10))
P(N["matched_pairs"]); json.dump(pairs, open(f"{H}/matched_pairs.json", "w"), indent=1)

P("\n# descriptive")
N["doc_type"] = dict(CC.Counter(D.doc_type)); N["own"] = dict(CC.Counter(D.own)); N["access"] = dict(CC.Counter(D.access))
N["readout"] = dict(CC.Counter(D.readout)); N["construction"] = dict(CC.Counter(D.construction))
N["dtypes"] = dict(CC.Counter(t for x in D.dec_types for t in x)); N["use"] = dict(CC.Counter(u for x in D.use for u in x))
N["domain"] = dict(CC.Counter(D.domain)); N["base"] = dict(CC.Counter(D.base))
N["fails"] = dict(CC.Counter(f for x in D.fails for f in x)); N["fails_any"] = int(D.fails.apply(bool).sum())
bn = CC.Counter(); disp = {}
for x in D.bench:
    for b in x: k = re.sub(r"[^a-z0-9]", "", b.lower()); bn[k] += 1; disp.setdefault(k, b)
N["benchmarks"] = [(disp[k], v) for k, v in bn.most_common(40)]
N["hygiene_rates"] = {c: round(100 * F[c].mean(), 1) for c in ["heldout", "multirun", "order_test", "contam", "stat", "calib", "selective", "latency", "cost", "code", "prereg", "peer", "vendor"]}
N["hygiene_counts"] = {c: [int(F[c].sum()), len(F)] for c in N["hygiene_rates"]}
wk = D.date.str[:10].where(D.date.str.match(r"2026-\d\d-\d\d"), None).dropna()
N["weekly"] = dict(sorted(CC.Counter(pd.to_datetime(wk).dt.to_period("W-SUN").astype(str)).items()))
N["serial_share"] = round(100 * D.serial.mean(), 1)
for k in ["doc_type", "own", "access", "readout", "construction", "dtypes", "use", "domain", "base", "fails", "hygiene_rates", "weekly"]: P(f"{k}: {N[k]}")
P(f"benchmarks: {N['benchmarks'][:25]}")
D.drop(columns=["authors"]).to_csv(f"{H}/studies.csv", index=False)
json.dump(N, open(f"{H}/numbers.json", "w"), indent=1, default=str)
open(f"{H}/numbers.txt", "w").write("\n".join(map(str, T))); print("\n".join(map(str, T)))
