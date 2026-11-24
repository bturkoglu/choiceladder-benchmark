"""Table III data: (a) most-studied model families, (b) selected new open models (from their own papers)."""
import json, os, re, glob, csv, collections as CC
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit")
km = json.load(open(f"{H}/bib_report.json"))["keymap"]
S = {r["key"]: r for r in csv.DictReader(open(f"{H}/studies.csv"))}
FAM = [("Jev (TypeSafe)", r"\bjev\b|typesafe", "closed API"), ("Laya", r"\blaya", "open weights"), ("Perplexity Decider", r"perplexity|pplx|decider", "closed API / open"),
       ("Kev", r"\bkev\b|kev-", "open weights"), ("Clef", r"\bclef", "open weights"), ("OpenAI Decisions", r"openai", "closed API"),
       ("Cloudflare decision models", r"cloudflare", "open weights"), ("OpenJev", r"openjev", "open weights"), ("Liquid AI", r"liquid", "closed API"),
       ("Microsoft Decision-1", r"microsoft", "closed API"), ("Gemini Decision 1", r"gemini decision|gemini-decision", "closed API"),
       ("Elephant-1 / Mammoth-1", r"elephant|mammoth", "closed API")]
fam = CC.defaultdict(list)
for k, s in S.items():
    e = json.load(open(f"{L}/extract/{k}.json")); names = " ".join(m.get("name", "") for m in e.get("decision_models", [])).lower()
    for f, p, _ in FAM:
        if re.search(p, names): fam[f].append((s["date"], k, s["role"]))
A = []
for f, _, acc in FAM:
    v = sorted(x for x in fam[f] if x[0][:4] == "2026")
    A.append(dict(family=f, access=acc, studies=len(fam[f]), independent=sum(x[2] == "independent" for x in fam[f]),
                  first=v[0][0] if v else "", first_cite=km[v[0][1]] if v else ""))
pick = ["10.20944_preprints202611.0781.v1", "arxiv_2611.26509", "arxiv_2611.07854", "arxiv_2611.06238", "arxiv_2610.20951",
        "arxiv_2610.34875", "10.17613_vq50q-4kz38", "arxiv_2610.18773", "arxiv_2609.36116", "arxiv_2611.24636"]
B = []
for k in pick:
    e = json.load(open(f"{L}/extract/{k}.json")); m = e["decision_models"][0]
    B.append(dict(model=m.get("name"), date=e.get("date"), params=m.get("params"), base=m.get("base_model"), readout=e.get("readout"),
                  construction=e.get("construction"), cite=km[k], title=e["title"][:70]))
json.dump(dict(families=A, new_models=B), open(f"{H}/census.json", "w"), indent=1)
for a in A: print(a)
print()
for b in B: print(b)
