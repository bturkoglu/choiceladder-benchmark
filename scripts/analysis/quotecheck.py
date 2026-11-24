"""Check every verbatim quote in lit/extract/*.json against its source text (whitespace/hyphenation-insensitive)."""
import json, glob, os, re, unicodedata
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lit"))
def norm(s):
    s = unicodedata.normalize("NFKC", s or "").replace("­", "")
    s = re.sub(r"-\s*\n\s*", "", s)                       # line-break hyphenation
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", "", s).lower()
tot = ok = 0; per = {}
for f in sorted(glob.glob("extract/*.json")):
    d = json.load(open(f)); k = os.path.basename(f)[:-5]
    src = f"pages/{k}.txt" if os.path.exists(f"pages/{k}.txt") else f"abstracts/{k}.txt"
    if not os.path.exists(src): continue
    T = norm(open(src, errors="ignore").read())
    qs = [d.get("headline_result", {}).get("quote")] + [x.get("quote") for x in d.get("key_claims", []) + d.get("limitations_stated", [])]
    qs = [q for q in qs if q]; good = sum(norm(q.replace("...", "")) in T or all(norm(p) in T for p in q.split("...") if p.strip()) for q in qs)
    tot += len(qs); ok += good; per[k] = (good, len(qs), d.get("evidence_level", "full_text"))
json.dump(per, open("../analysis/quotecheck.json", "w"), indent=0)
ft = [v for v in per.values() if v[2] == "full_text"]; ab = [v for v in per.values() if v[2] != "full_text"]
print(f"all: {ok}/{tot} verbatim ({100*ok/tot:.1f}%)")
print(f"full text: {sum(v[0] for v in ft)}/{sum(v[1] for v in ft)}; abstract-only: {sum(v[0] for v in ab)}/{sum(v[1] for v in ab)}")
