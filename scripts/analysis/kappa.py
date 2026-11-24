"""Agreement between the human coder (handcheck/kodlama.xlsx returned by the student) and the LLM labels.
usage: kappa.py <returned kodlama.xlsx>  -> analysis/kappa.json + printed table. P001 (worked example) is excluded."""
import json, os, sys, collections as CC
import openpyxl
H = os.path.dirname(os.path.abspath(__file__))
key = json.load(open(f"{H}/handcheck_key.json")); code2 = {}
for pid, v in key.items():
    p = f"{H}/code2/{v['key']}.json"
    if os.path.exists(p): code2[pid] = json.load(open(p))
ws = openpyxl.load_workbook(sys.argv[1])["2_Kodlama"]; head = [c.value for c in ws[1]]
H_ = {pid: dict(zip(head, [c.value for c in row])) for row in ws.iter_rows(min_row=2) for pid in [row[0].value] if pid}
OUT = {"daha iyi": "decision_model_better", "karışık": "mixed", "eşit": "tied", "daha kötü": "decision_model_worse", "karşılaştırma yok": "no_comparison"}
OWN = {"kendi modeli": "yes", "başkasının modeli": "no", "ikisi de": "mixed"}
BASE = {"üretken LLM": "generative_llm", "LLM log-olasılık": "llm_logprob_readout", "ince ayarlı sınıflandırıcı": "finetuned_encoder_or_classifier",
        "başka decision model": "other_decision_model", "embedding / kNN": "embedding_or_knn", "kural / çoğunluk": "rules_or_majority", "insan": "human", "yok": "none"}
SPD = {"daha hızlı/ucuz ve aynı veya daha iyi": "faster_cheaper_same_or_better", "daha hızlı/ucuz ama daha az doğru": "faster_cheaper_but_less_accurate",
       "hız/maliyet yok": "not_reported", "diğer": "other"}
def kappa(pairs):
    n = len(pairs)
    if n == 0: return None, 0, None
    po = sum(a == b for a, b in pairs) / n; ca = CC.Counter(a for a, _ in pairs); cb = CC.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0), n, round(100 * po, 1)
items = {
 "is_dm (S1)": lambda h, k, c: ({"evet": True, "hayır": False}.get(h["S1 Konu"]), k["is_dm"]),
 "own model (S2)": lambda h, k, c: (OWN.get(h["S2 Kimin modeli"]), (c or {}).get("own_model")),
 "role builder vs not (S2)": lambda h, k, c: (None if h["S2 Kimin modeli"] not in OWN else OWN[h["S2 Kimin modeli"]] != "no", (c or {}).get("own_model") in ("yes", "mixed")),
 "strongest baseline (S3)": lambda h, k, c: (BASE.get(h["S3 En güçlü rakip"]), (c or {}).get("strongest_baseline_class")),
 "outcome (S4)": lambda h, k, c: (OUT.get(h["S4 Sonuç"]), k["outcome"]),
 "outcome 3-way better/other/worse": lambda h, k, c: tuple({"decision_model_better": "b", "decision_model_worse": "w"}.get(x, "o") if x else None for x in (OUT.get(h["S4 Sonuç"]), k["outcome"])),
 "speed/cost (S5)": lambda h, k, c: (SPD.get(h["S5 Hız-maliyet"]), k["speed_cost"]),
}
res = {}; dis = []
for name, f in items.items():
    pairs = []
    for pid, k in key.items():
        if k.get("example_excluded_from_kappa") or pid not in H_: continue
        a, b = f(H_[pid], k, code2.get(pid))
        if a is not None and b is not None: pairs.append((a, b))
        if name == "outcome (S4)" and a is not None and a != b: dis.append((pid, k["key"], a, b))
    kp, n, po = kappa(pairs); res[name] = dict(kappa=kp, n=n, agreement_pct=po); print(f"{name:34s} n={n:3d} agreement {po}%  kappa {kp}")
res["outcome_disagreements"] = dis
json.dump(res, open(f"{H}/kappa.json", "w"), indent=1, ensure_ascii=False)
