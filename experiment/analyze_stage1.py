"""Stage-1 analysis as fixed in PROTOCOL.md (v1.0, additions, A2-A4 and notes). Reads results/stage1/*.jsonl and sets.json,
writes results/stage1_analysis.json and .txt.
Measures: accuracy, macro-F1, NLL (probabilities clipped at 1e-4 and renormalised, A3 note), multi-class Brier and top-label
ECE with 10 equal-mass bins (returned values), option-order flips (main order + 3 permutations on the 250-item subset),
label-name swap (SST-5, BRIGHTER), temperature scaling fitted on the 1,200 calibration items (A2.2, secondary), latency,
generative arm (A2.1), refusals (hosted). Primary endpoint: mean over the Tier 2 sets of (decision model accuracy minus its
primary comparator), paired bootstrap of items within each set (2,000 resamples, seed 20261124); smallest difference of
interest 2 points. POST HOC (note of 1 Dec, 23:45): the same endpoint without IntentGrasp and the hosted-agreement check."""
import json, glob, os, math, collections as CC
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = f"{H}/results/stage1"
T1 = ["banking77", "sst5", "boolq", "agnews"]; T2 = ["wildframe", "intentgrasp", "brighter", "arxivfresh"]; SETS = T1 + T2
SETS_J = json.load(open(f"{R}/sets.json"))
NOPT = {s: {it["id"]: len(it["options"]) for it in SETS_J[s]} for s in SETS}
DM = ["kev08", "kev4", "decider2b", "laya", "beveridge"]
PRIMARY = {"kev08": "qwen08base", "kev4": "qwen4base", "decider2b": "qwen2base", "laya": "deberta_nli", "beveridge": "deberta_nli"}
INSTRUCT = {"kev08": "qwen08inst", "kev4": "qwen4inst", "decider2b": "qwen2inst"}
GEN = {"kev08": "qwen08inst_gen", "kev4": "qwen4inst_gen", "decider2b": "qwen2inst_gen"}
HOSTED = ["jev114", "geminidec1", "gpt6luna"]
NAMES = {"kev08": "Kev-0.8B", "kev4": "Kev-4B", "decider2b": "Decider-2B", "laya": "Laya", "beveridge": "Beveridge-Large-C",
         "qwen08base": "Qwen3.5-0.8B-Base", "qwen08inst": "Qwen3.5-0.8B", "qwen2base": "Qwen3.5-2B-Base", "qwen2inst": "Qwen3.5-2B",
         "qwen4base": "Qwen3.5-4B-Base", "qwen4inst": "Qwen3.5-4B", "deberta_nli": "DeBERTa-v3-large NLI",
         "qwen08inst_gen": "Qwen3.5-0.8B (generation)", "qwen2inst_gen": "Qwen3.5-2B (generation)", "qwen4inst_gen": "Qwen3.5-4B (generation)",
         "jev114": "Jev (jev-1.14.0)", "geminidec1": "Gemini Decision 1", "gpt6luna": "OpenAI Decisions (gpt-6-luna)"}
B, SEED = 2000, 20261124

D = CC.defaultdict(dict)                                   # D[arm][set] = {kind: {id: row}}
for f in sorted(glob.glob(f"{R}/*.jsonl")):
    arm, s = os.path.basename(f)[:-6].split("__"); k = CC.defaultdict(dict)
    for l in open(f):
        r = json.loads(l); k[r["kind"]][r["id"]] = r
    D[arm][s] = k
ARMS = sorted(D)
out = {"arms": {a: NAMES.get(a, a) for a in ARMS}}; TXT = []
def P(s=""): TXT.append(str(s)); print(s)

def clip(p): q = np.maximum(np.asarray(p, float), 1e-4); return q / q.sum()
def metrics(rows, s):
    ids = list(rows); g = [rows[i]["gold"] for i in ids]; pr = [rows[i].get("pred") for i in ids]
    acc = float(np.mean([a == b for a, b in zip(g, pr)]))
    labs = sorted(set(g)); f1 = []
    for c in labs:
        tp = sum(a == c and b == c for a, b in zip(g, pr)); fp = sum(a != c and b == c for a, b in zip(g, pr)); fn = sum(a == c and b != c for a, b in zip(g, pr))
        f1.append(0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    m = dict(n=len(ids), acc=round(acc, 4), macro_f1=round(float(np.mean(f1)), 4),
             chance=round(float(np.mean([1 / NOPT[s][i] for i in ids])), 4))
    if any("refusal" in rows[i] for i in ids): m["refusals"] = sum(bool(rows[i].get("refusal")) for i in ids)
    if any("error" in rows[i] for i in ids): m["errors"] = sum("error" in rows[i] for i in ids)
    if any("valid" in rows[i] for i in ids): m["valid"] = round(float(np.mean([bool(rows[i].get("valid")) for i in ids])), 4)
    cal = [i for i in ids if rows[i].get("probs")]
    if cal:
        nll, bri, conf, cor = [], [], [], []
        for i in cal:
            p = rows[i]["probs"]; opts = list(p); v = np.array([p[o] for o in opts], float); y = np.array([o == rows[i]["gold"] for o in opts], float)
            nll.append(-math.log(clip(v)[y.argmax()]) if y.any() else float("nan")); bri.append(float(((v - y) ** 2).sum()))
            conf.append(float(v.max())); cor.append(float(opts[int(v.argmax())] == rows[i]["gold"]))
        m.update(n_cal=len(cal), nll=round(float(np.nanmean(nll)), 4), brier=round(float(np.mean(bri)), 4), ece=round(ece(conf, cor), 4))
    return m
def ece(conf, cor, nb=10):
    o = np.argsort(conf, kind="stable"); conf, cor = np.asarray(conf)[o], np.asarray(cor)[o]
    return float(sum(len(b) / len(conf) * abs(cor[b].mean() - conf[b].mean()) for b in np.array_split(np.arange(len(conf)), nb) if len(b)))

# ---- per-model, per-set table
P("# main pass: accuracy / macro-F1 / NLL / Brier / ECE (as shipped)")
out["main"] = {}
for a in ARMS:
    out["main"][a] = {s: metrics(D[a][s]["main"], s) for s in SETS if s in D[a]}
    t1 = np.mean([out["main"][a][s]["acc"] for s in T1]); t2 = np.mean([out["main"][a][s]["acc"] for s in T2])
    out["main"][a]["_mean"] = dict(tier1_acc=round(float(t1), 4), tier2_acc=round(float(t2), 4))
    P(f"{NAMES.get(a, a):34s} " + " ".join(f"{s[:6]}={out['main'][a][s]['acc']:.3f}" for s in SETS) + f" | T1 {t1:.3f} T2 {t2:.3f}")

# ---- paired differences with bootstrap
rng = np.random.default_rng(SEED)
IDX = {s: [rng.integers(0, len(SETS_J[s]), len(SETS_J[s])) for _ in range(B)] for s in SETS}   # one shared resample plan
def correct(a, s):
    rows = D[a][s]["main"]; return np.array([rows[it["id"]].get("pred") == rows[it["id"]]["gold"] for it in SETS_J[s]], float)
def diff(a, b, sets):
    d = {s: correct(a, s) - correct(b, s) for s in sets}
    est = float(np.mean([d[s].mean() for s in sets]))
    bs = np.array([np.mean([d[s][IDX[s][r]].mean() for s in sets]) for r in range(B)])
    return [round(100 * est, 1), round(100 * float(np.percentile(bs, 2.5)), 1), round(100 * float(np.percentile(bs, 97.5)), 1)], bs
def did(a, b):
    d = {s: correct(a, s) - correct(b, s) for s in SETS}
    f = lambda r: np.mean([d[s][IDX[s][r]].mean() for s in T1]) - np.mean([d[s][IDX[s][r]].mean() for s in T2])
    est = np.mean([d[s].mean() for s in T1]) - np.mean([d[s].mean() for s in T2]); bs = np.array([f(r) for r in range(B)])
    return [round(100 * float(est), 1), round(100 * float(np.percentile(bs, 2.5)), 1), round(100 * float(np.percentile(bs, 97.5)), 1)]
P("\n# PRIMARY: Tier 2 mean of (decision model - primary comparator), accuracy points, 95% bootstrap; SDI 2 points")
out["primary"] = {}; out["secondary"] = {}
for a in DM:
    c = PRIMARY[a]; e, _ = diff(a, c, T2); e_noig, _ = diff(a, c, [s for s in T2 if s != "intentgrasp"])
    per = {s: round(100 * float((correct(a, s) - correct(c, s)).mean()), 1) for s in SETS}
    verdict = "better by more than SDI" if e[1] > 2 else "worse" if e[2] < 0 else "better (interval excludes 0, not SDI)" if e[1] > 0 else "no clear difference"
    out["primary"][a] = dict(comparator=c, tier2_diff=e, verdict=verdict, per_set=per, tier2_without_intentgrasp_POSTHOC=e_noig,
                             tier1_diff=diff(a, c, T1)[0], did_tier1_minus_tier2=did(a, c))
    P(f"  {NAMES[a]:18s} vs {NAMES[c]:22s} T2 {e}  ({verdict});  without IntentGrasp (post hoc) {e_noig};  T1 {out['primary'][a]['tier1_diff']};  DiD {out['primary'][a]['did_tier1_minus_tier2']}")
    P(f"      per set {per}")
    sec = {}
    if a in INSTRUCT: sec["vs_instruct_scored"] = diff(a, INSTRUCT[a], T2)[0]; sec["vs_instruct_generation"] = diff(a, GEN[a], T2)[0]; sec["vs_instruct_generation_without_intentgrasp_POSTHOC"] = diff(a, GEN[a], [x for x in T2 if x != "intentgrasp"])[0]   # post hoc (3 Dec, after review)
    for h in HOSTED: sec[f"vs_{h}"] = diff(a, h, T2)[0]
    out["secondary"][a] = sec; P(f"      secondary (T2): {sec}")
P("\n# generative arm vs scored readout of the same instruct model (T2 mean, points)")
out["generation_vs_scoring"] = {}
for a, g in GEN.items():
    i = INSTRUCT[a]; out["generation_vs_scoring"][g] = dict(T2=diff(g, i, T2)[0], T1=diff(g, i, T1)[0]); P(f"  {NAMES[g]} minus {NAMES[i]}: {out['generation_vs_scoring'][g]}")

# ---- option-order flips and label swap
P("\n# option-order flips (share of the 250 subset items whose choice differs across main order and 3 permutations)")
out["flips"] = {}; out["swap"] = {}
for a in ARMS:
    if "perm1" not in D[a][SETS[0]] and "perm1" not in D[a].get("sst5", {}): continue
    fl = {}
    for s in SETS:
        k = D[a][s]; ids = [i for i in k.get("perm1", {}) if all(i in k.get(x, {}) and k[x][i].get("pred") for x in ["main", "perm1", "perm2", "perm3"])]
        if ids: fl[s] = round(float(np.mean([len({k[x][i]["pred"] for x in ["main", "perm1", "perm2", "perm3"]}) > 1 for i in ids])), 4)
    fl["_mean"] = round(float(np.mean([fl[s] for s in SETS if s in fl])), 4); out["flips"][a] = fl
    sw = {}
    for s in ["sst5", "brighter"]:
        k = D[a][s]; ids = [i for i in k.get("swap", {}) if k["swap"][i].get("pred") and k["main"][i].get("pred")]
        if ids: sw[s] = dict(changed=round(float(np.mean([k["swap"][i]["pred"] != k["main"][i]["pred"] for i in ids])), 4),
                             acc_main=round(float(np.mean([k["main"][i]["pred"] == k["main"][i]["gold"] for i in ids])), 4),
                             acc_swap=round(float(np.mean([k["swap"][i]["pred"] == k["swap"][i]["gold"] for i in ids])), 4), n=len(ids))
    out["swap"][a] = sw
    P(f"  {NAMES.get(a, a):34s} flips mean {fl['_mean']:.3f}  " + " ".join(f"{s[:6]}={fl[s]:.2f}" for s in SETS if s in fl) + f" | swap {sw}")

# ---- temperature scaling (secondary, A2.2)
P("\n# temperature scaling: T fitted on the 1,200 calibration items, applied to the test probabilities (T2 / all-set means)")
out["temperature"] = {}
def lp(rows):
    X = []
    for r in rows:
        if not r.get("probs"): continue
        opts = list(r["probs"]); v = clip([r["probs"][o] for o in opts])
        if r["gold"] in opts: X.append((np.log(v), opts.index(r["gold"])))
    return X
def nll_T(X, T): return float(np.mean([-(l / T)[y] + np.log(np.exp(l / T - (l / T).max()).sum()) + (l / T).max() for l, y in X]))
for a in ARMS:
    cal = [r for s in T1 for r in D[a][s].get("calib", {}).values()]
    if not cal or not any(r.get("probs") for r in cal): continue
    X = lp(cal); grid = np.exp(np.linspace(np.log(0.05), np.log(20), 301)); T = float(grid[int(np.argmin([nll_T(X, t) for t in grid]))])
    res = {"T": round(T, 3), "n_fit": len(X)}
    for s in SETS:
        rows = [r for r in D[a][s]["main"].values() if r.get("probs") and r["gold"] in r["probs"]]
        Xs = lp(rows); conf, cor = [], []
        for l, y in Xs:
            p = np.exp(l / T - (l / T).max()); p /= p.sum(); conf.append(float(p.max())); cor.append(float(p.argmax() == y))
        res[s] = dict(nll=round(nll_T(Xs, T), 4), ece=round(ece(conf, cor), 4))
    res["_mean_T2"] = dict(nll_before=round(float(np.mean([out["main"][a][s]["nll"] for s in T2])), 4), nll_after=round(float(np.mean([res[s]["nll"] for s in T2])), 4),
                           ece_before=round(float(np.mean([out["main"][a][s]["ece"] for s in T2])), 4), ece_after=round(float(np.mean([res[s]["ece"] for s in T2])), 4))
    out["temperature"][a] = res; P(f"  {NAMES.get(a, a):34s} T={T:.2f}  T2 {res['_mean_T2']}")

# ---- latency
P("\n# latency per decision (s), main pass; open models on one NVIDIA L4 at batch 1, hosted = API round trip from the author's machine")
out["latency"] = {}
for a in ARMS:
    sec = [r["sec"] for s in SETS for r in D[a][s]["main"].values() if r.get("sec") is not None]
    if sec: out["latency"][a] = dict(median=round(float(np.median(sec)), 4), p95=round(float(np.percentile(sec, 95)), 4), n=len(sec),
                                     banking77_median=round(float(np.median([r["sec"] for r in D[a]["banking77"]["main"].values() if r.get("sec") is not None])), 4))
    if sec: P(f"  {NAMES.get(a, a):34s} {out['latency'][a]}")

# ---- IntentGrasp check (POST HOC)
ig = SETS_J["intentgrasp"]; hp = {h: D[h]["intentgrasp"]["main"] for h in HOSTED}
agree = [it["id"] for it in ig if len({hp[h][it["id"]].get("pred") for h in HOSTED}) == 1 and hp[HOSTED[0]][it["id"]].get("pred")]
wrong = [i for i in agree if hp[HOSTED[0]][i]["pred"] != hp[HOSTED[0]][i]["gold"]]
best = max(ARMS, key=lambda a: out["main"][a]["intentgrasp"]["acc"])
out["intentgrasp_POSTHOC"] = dict(n=len(ig), hosted_all_agree=len(agree), hosted_agree_and_differ_from_gold=len(wrong),
                                  share_agree_differ=round(len(wrong) / len(ig), 3), chance=out["main"]["laya"]["intentgrasp"]["chance"],
                                  best_arm=[best, out["main"][best]["intentgrasp"]["acc"]])
P(f"\n# IntentGrasp (post hoc): {out['intentgrasp_POSTHOC']}")
json.dump(out, open(f"{H}/results/stage1_analysis.json", "w"), indent=1); open(f"{H}/results/stage1_analysis.txt", "w").write("\n".join(TXT) + "\n")
