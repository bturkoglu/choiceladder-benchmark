"""Scores the returned IntentGrasp label check (50 random items, seed 20261203; see make_check.py).
Step 1: the coder picked the best option without seeing the dataset answer (0 = none fits).
Step 2: the coder saw the dataset answer and judged whether it fits the text (Evet / Kismen / Hayir / Emin degilim).
Also scores every model on the same 50 items against the dataset answer and against the coder's step-1 choice.
Usage: python score_check.py returned/<file>.xlsx  -> writes check_result.json and prints a summary."""
import json, os, sys, collections, math
import openpyxl
H = os.path.dirname(os.path.abspath(__file__)); R = f"{H}/../results/stage1"
key = json.load(open(f"{H}/key.json")); S = {it["id"]: it for it in json.load(open(f"{R}/sets.json"))["intentgrasp"]}
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
s1 = {int(r[0]): r for r in wb["Adim1"].iter_rows(min_row=2, values_only=True) if r[0] is not None}
s2 = {int(r[0]): r for r in wb["Adim2"].iter_rows(min_row=2, values_only=True) if r[0] is not None}
assert len(key) == 50 and set(s1) == set(s2) == set(range(1, 51))
def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h), 1), round(100 * (c + h), 1)
rows = []
for k in key:
    it = S[k["id"]]; a = s1[k["no"]]; b = s2[k["no"]]
    # the sheet shows the dataset answer as text; make sure it is the frozen gold label
    assert str(b[2]).strip() == it["gold"].strip(), (k["no"], b[2], it["gold"])
    pick = int(a[4]); human = it["options"][pick - 1] if pick > 0 else None
    rows.append(dict(no=k["no"], id=k["id"], task=it["task"], n_options=len(it["options"]), gold=it["gold"], human=human,
                     human_is_gold=(human == it["gold"]), fit=str(b[3]).strip(), hosted_agree_not_gold=k["hosted_agree_not_gold"]))
n = len(rows); agree = sum(r["human_is_gold"] for r in rows); none = sum(r["human"] is None for r in rows)
fit = collections.Counter(r["fit"] for r in rows)
out = {"n": n, "step1_agree_with_gold": agree, "step1_agree_ci": wilson(agree, n), "step1_none_fits": none,
       "step2_fit": dict(fit), "step2_not_or_partly": fit["Hayır"] + fit["Kısmen"],
       "chance_mean": round(100 * sum(1 / r["n_options"] for r in rows) / n, 1)}
# models on the same 50 items: accuracy against the dataset answer and against the coder's step-1 choice
arms = sorted(f.split("__")[0] for f in os.listdir(R) if f.endswith("__intentgrasp.jsonl"))
acc = {}
for arm in arms:
    P = {}
    for l in open(f"{R}/{arm}__intentgrasp.jsonl"):
        r = json.loads(l)
        if r.get("kind") == "main": P[r["id"]] = r.get("pred")
    g = sum(P.get(r["id"]) == r["gold"] for r in rows)
    hr = [r for r in rows if r["human"] is not None]
    h = sum(P.get(r["id"]) == r["human"] for r in hr)
    acc[arm] = {"vs_gold": round(100 * g / n, 1), "vs_human": round(100 * h / len(hr), 1), "n_human": len(hr)}
out["model_accuracy"] = acc
# hosted consensus items in the sample
hc = [r for r in rows if r["hosted_agree_not_gold"]]
out["hosted_consensus_not_gold"] = {"n": len(hc), "human_picks_gold": sum(r["human_is_gold"] for r in hc),
                                    "fit": dict(collections.Counter(r["fit"] for r in hc))}
out["by_task"] = {t: {"n": sum(r["task"] == t for r in rows), "agree": sum(r["human_is_gold"] for r in rows if r["task"] == t),
                      "fit_no": sum(r["fit"] == "Hayır" for r in rows if r["task"] == t)} for t in sorted({r["task"] for r in rows})}
out["rows"] = rows
json.dump(out, open(f"{H}/check_result.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))
