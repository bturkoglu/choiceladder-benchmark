"""Quote check, second pass (2026-12-01). The first checker (quotecheck.py) searched the -layout text, where two-column
pages interleave the columns. Here every quote is searched in three texts of the same PDF: layout order, reading order
(pdftotext without -layout) and reading order with line-break hyphens removed. Reported per study AND per label-bearing
quote (headline_result), so that the outcome label of a study can be tied to a verified passage.
Output: analysis/quotecheck2.json  {key: {headline: bool|None, matched: n, total: n, level: ...}}"""
import json, glob, os, re, subprocess, unicodedata, collections as C
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit"); os.makedirs(f"{L}/pages_raw", exist_ok=True)
def norm(s):
    s = unicodedata.normalize("NFKC", s or "").replace("­", ""); s = re.sub(r"-\s*\n\s*", "", s)
    for a, b in (("“", '"'), ("”", '"'), ("’", "'"), ("‘", "'"), ("–", "-"), ("—", "-"), ("−", "-")): s = s.replace(a, b)
    return re.sub(r"\s+", "", s).lower()
def loose(s): return re.sub(r"[^a-z0-9]", "", norm(s))        # ignores punctuation and symbols (ligatures, math, dashes)
def texts(k):
    out = []
    for p in (f"{L}/pages/{k}.txt", f"{L}/abstracts/{k}.txt"):
        if os.path.exists(p): out.append(open(p, errors="ignore").read())
    pdf = f"{L}/pdfs/{k}.pdf"; raw = f"{L}/pages_raw/{k}.txt"
    if os.path.exists(pdf):
        if not os.path.exists(raw): open(raw, "w").write(subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout)
        out.append(open(raw, errors="ignore").read())
    return out
def found(q, T, Tl):
    parts = [p for p in q.split("...") if p.strip()] or [q]
    if all(any(norm(p) in t for t in T) for p in parts): return "exact"
    if all(len(loose(p)) >= 25 and any(loose(p) in t for t in Tl) for p in parts): return "loose"
    return None
per = {}; tot = C.Counter()
for f in sorted(glob.glob(f"{L}/extract/*.json")):
    d = json.load(open(f)); k = os.path.basename(f)[:-5]; raw = texts(k)
    if not raw: continue
    T = [norm(t) for t in raw]; Tl = [loose(t) for t in raw]
    h = d.get("headline_result") if isinstance(d.get("headline_result"), dict) else {}
    qs = [("headline", h.get("quote"))] + [("claim", x.get("quote")) for x in d.get("key_claims", [])] + [("limitation", x.get("quote")) for x in d.get("limitations_stated", [])]
    res = [(kind, found(q, T, Tl)) for kind, q in qs if q]
    hv = next((r for kind, r in res if kind == "headline"), "absent")
    per[k] = dict(headline=hv, matched=sum(1 for _, r in res if r), exact=sum(1 for _, r in res if r == "exact"), total=len(res), level=d.get("evidence_level", "full_text"))
    for _, r in res: tot[r or "unmatched"] += 1
json.dump(per, open(f"{H}/quotecheck2.json", "w"), indent=0)
n = sum(tot.values()); print("quotes", n, dict(tot), f"matched {100*(n-tot['unmatched'])/n:.1f}%")
print("headline status:", C.Counter(str(v["headline"]) for v in per.values()))
print("studies with zero matched quotes:", sum(1 for v in per.values() if v["matched"] == 0))
