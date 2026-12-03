"""Supervised ModernBERT-large reference (PROTOCOL.md amendment A5). Reads results/sup/mbert_s{seed}__{set}.jsonl and the
stage-1 predictions, writes results/sup_analysis.json and .txt.
Per seed: accuracy, macro-F1, NLL (clipped at 1e-4), Brier, top-label ECE (10 equal-mass bins), same code as analyze_stage1.py;
reported as mean and range over seeds 1-3. Latency: median and p95 at batch 1, seed 1, NVIDIA L4.
A reference, not a competitor: it enters no primary endpoint. The comparison rows (Tier 1 accuracy of the stage-1 arms, and
their latency on the same four sets) are descriptive."""
import json, glob, os, math, collections as CC
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R1 = f"{H}/results/stage1"; RS = f"{H}/results/sup"
T1 = ["banking77", "sst5", "boolq", "agnews"]; SEEDS = [1, 2, 3]
SETS_J = json.load(open(f"{R1}/sets.json")); NOPT = {s: {it["id"]: len(it["options"]) for it in SETS_J[s]} for s in T1}
TXT = []
def P(s=""): TXT.append(str(s)); print(s)
def clip(p): q = np.maximum(np.asarray(p, float), 1e-4); return q / q.sum()
def ece(conf, cor, nb=10):
    o = np.argsort(conf, kind="stable"); conf, cor = np.asarray(conf)[o], np.asarray(cor)[o]
    return float(sum(len(b) / len(conf) * abs(cor[b].mean() - conf[b].mean()) for b in np.array_split(np.arange(len(conf)), nb) if len(b)))
def metrics(rows):
    ids = list(rows); g = [rows[i]["gold"] for i in ids]; pr = [rows[i]["pred"] for i in ids]
    f1 = []
    for c in sorted(set(g)):
        tp = sum(a == c and b == c for a, b in zip(g, pr)); fp = sum(a != c and b == c for a, b in zip(g, pr)); fn = sum(a == c and b != c for a, b in zip(g, pr))
        f1.append(0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    nll, bri, conf, cor = [], [], [], []
    for i in ids:
        p = rows[i]["probs"]; opts = list(p); v = np.array([p[o] for o in opts], float); y = np.array([o == rows[i]["gold"] for o in opts], float)
        nll.append(-math.log(clip(v)[y.argmax()])); bri.append(float(((v - y) ** 2).sum()))
        conf.append(float(v.max())); cor.append(float(opts[int(v.argmax())] == rows[i]["gold"]))
    return dict(n=len(ids), acc=float(np.mean([a == b for a, b in zip(g, pr)])), macro_f1=float(np.mean(f1)),
                nll=float(np.mean(nll)), brier=float(np.mean(bri)), ece=ece(conf, cor))

def load(path):
    return {r["id"]: r for r in map(json.loads, open(path))}
S = {(sd, s): load(f"{RS}/mbert_s{sd}__{s}.jsonl") for sd in SEEDS for s in T1}
for (sd, s), rows in S.items():   # every frozen item, no extras, gold matches sets.json
    assert set(rows) == {it["id"] for it in SETS_J[s]}, (sd, s)
    assert all(rows[it["id"]]["gold"] == it["gold"] for it in SETS_J[s]), (sd, s)

out = {"per_seed": {}, "summary": {}, "comparison_tier1_acc": {}, "latency": {}}
P("# Supervised ModernBERT-large (A5): mean [min, max] over seeds 1-3, 500 frozen test items per set")
KEYS = ["acc", "macro_f1", "nll", "brier", "ece"]
for s in T1 + ["_tier1_mean"]:
    if s == "_tier1_mean":
        per = {sd: {k: float(np.mean([out["per_seed"][s2][str(sd)][k] for s2 in T1])) for k in KEYS} for sd in SEEDS}
    else:
        per = {sd: metrics(S[(sd, s)]) for sd in SEEDS}; out["per_seed"][s] = {str(sd): per[sd] for sd in SEEDS}
    summ = {k: dict(mean=round(float(np.mean([per[sd][k] for sd in SEEDS])), 4), min=round(min(per[sd][k] for sd in SEEDS), 4),
                    max=round(max(per[sd][k] for sd in SEEDS), 4)) for k in KEYS}
    out["summary"][s] = summ
    P(f"  {s:12s} " + "  ".join(f"{k} {summ[k]['mean']:.3f} [{summ[k]['min']:.3f}, {summ[k]['max']:.3f}]" for k in KEYS))

# descriptive comparison with stage-1 arms on the same items (main pass, as shipped)
A1 = json.load(open(f"{H}/results/stage1_analysis.json"))
P("\n# Tier 1 accuracy, same 500 items per set (stage-1 arms, main pass) vs the supervised reference (seed mean)")
rows = {a: {s: A1["main"][a][s]["acc"] for s in T1} for a in A1["main"]}
rows["mbert_sup"] = {s: out["summary"][s]["acc"]["mean"] for s in T1}
for a in sorted(rows, key=lambda a: -np.mean(list(rows[a].values()))):
    m = float(np.mean(list(rows[a].values()))); out["comparison_tier1_acc"][a] = dict(**{s: round(v, 4) for s, v in rows[a].items()}, mean=round(m, 4))
    P(f"  {A1['arms'].get(a, 'ModernBERT-large supervised'):34s} " + " ".join(f"{s[:6]}={rows[a][s]:.3f}" for s in T1) + f" | mean {m:.3f}")

# latency on the four Tier 1 sets, batch 1, NVIDIA L4 (open models); seed 1 for the reference
P("\n# latency per decision (s), Tier 1 sets only, batch 1")
sec = [r["sec"] for s in T1 for r in S[(1, s)].values()]
out["latency"]["mbert_sup"] = dict(median=round(float(np.median(sec)), 4), p95=round(float(np.percentile(sec, 95)), 4), n=len(sec))
for f in sorted(glob.glob(f"{R1}/*__banking77.jsonl")):
    a = os.path.basename(f).split("__")[0]; sec = []
    for s in T1:
        for l in open(f"{R1}/{a}__{s}.jsonl"):
            r = json.loads(l)
            if r.get("kind") == "main" and r.get("sec") is not None: sec.append(r["sec"])
    if sec: out["latency"][a] = dict(median=round(float(np.median(sec)), 4), p95=round(float(np.percentile(sec, 95)), 4), n=len(sec))
for a, v in sorted(out["latency"].items(), key=lambda x: x[1]["median"]):
    P(f"  {A1['arms'].get(a, 'ModernBERT-large supervised'):34s} median {v['median']:.4f}  p95 {v['p95']:.4f}  n {v['n']}")

json.dump(out, open(f"{H}/results/sup_analysis.json", "w"), indent=1)
open(f"{H}/results/sup_analysis.txt", "w").write("\n".join(TXT) + "\n")
