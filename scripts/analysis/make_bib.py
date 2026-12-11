"""Verified BibTeX for every corpus study: arXiv API for arXiv ids, doi.org CSL-JSON (Crossref/DataCite) for DOIs.
Writes tex/corpus.bib and analysis/bib_report.json. Records that cannot be verified are listed, never invented.
Afterwards run analysis/escape_bib_names.py on tex/*.bib and tex_tr/*.bib (LaTeX accents in author names for pdfLaTeX/BibTeX)."""
import json, os, re, glob, time, subprocess, xml.etree.ElementTree as ET, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit"); T = os.path.join(H, "..", "tex"); os.makedirs(T, exist_ok=True)
import csv
keys = [r["key"] for r in csv.DictReader(open(f"{H}/studies.csv"))]
extra = ["arxiv_2609.32160", "arxiv_2610.33775", "10.20944_preprints202611.0760.v1", "10.20944_preprints202611.2129.v1"]
keys = list(dict.fromkeys(keys + extra))
inc = {r["key"].replace("/", "_"): r for r in json.load(open(f"{L}/included.json"))}
def curl(u, accept=None):
    a = ["curl", "-sL", "--max-time", "40", "-A", "ResearchOS/0.1 (academic literature review)"]
    if accept: a += ["-H", f"Accept: {accept}"]
    return subprocess.run(a + [u], capture_output=True, text=True).stdout
def bkey(k): return "c_" + re.sub(r"[^A-Za-z0-9]", "", k.replace("arxiv_", "ax").replace("zenodo_", "zen"))[:40]
def tex(s):
    s = unicodedata.normalize("NFC", s or "").replace("\n", " ")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_")]: s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()
out, report = [], {"ok": [], "failed": []}
ax = [k for k in keys if k.startswith("arxiv_")]
for i in range(0, len(ax), 40):
    ids = ",".join(k[6:] for k in ax[i:i + 40])
    x = curl(f"https://export.arxiv.org/api/query?id_list={ids}&max_results=50"); time.sleep(3.5)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try: root = ET.fromstring(x)
    except Exception: report["failed"] += ax[i:i + 40]; continue
    got = {}
    for e in root.findall("a:entry", ns):
        aid = re.sub(r"v\d+$", "", e.find("a:id", ns).text.split("/abs/")[-1])
        got[aid] = dict(title=e.find("a:title", ns).text, authors=[a.find("a:name", ns).text for a in e.findall("a:author", ns)],
                        year=e.find("a:published", ns).text[:4])
    for k in ax[i:i + 40]:
        g = got.get(k[6:])
        if not g: report["failed"].append(k); continue
        out.append(f"@misc{{{bkey(k)},\n  title = {{{{{tex(g['title'])}}}}},\n  author = {{{tex(' and '.join(g['authors']))}}},\n  year = {{{g['year']}}},\n"
                   f"  eprint = {{{k[6:]}}},\n  archivePrefix = {{arXiv}},\n  howpublished = {{arXiv:{k[6:]}}}\n}}")
        report["ok"].append(k)
for k in [k for k in keys if not k.startswith("arxiv_")]:
    r = inc.get(k, {}); doi = r.get("doi") or (None if k.startswith("https") else k.replace("_", "/", 1))
    if k.startswith("zenodo_"): doi = "10.5281/zenodo." + k[7:]
    if not doi: report["failed"].append(k); continue
    doi = re.sub(r"^https?://doi.org/", "", doi)
    try: c = json.loads(curl(f"https://doi.org/{doi}", "application/vnd.citationstyles.csl+json"))
    except Exception: report["failed"].append(k); continue
    au = [" ".join(x for x in [a.get("given"), a.get("family")] if x) or a.get("literal", "") for a in c.get("author", [])]
    yr = (c.get("issued", {}).get("date-parts") or [[None]])[0][0] or (c.get("published", {}).get("date-parts") or [[None]])[0][0]
    pub = c.get("container-title") or c.get("publisher") or ""
    if isinstance(pub, list): pub = pub[0] if pub else ""
    out.append(f"@misc{{{bkey(k)},\n  title = {{{{{tex(c.get('title') if isinstance(c.get('title'), str) else (c.get('title') or [''])[0])}}}}},\n"
               f"  author = {{{tex(' and '.join(au)) or 'Anonymous'}}},\n  year = {{{yr}}},\n  howpublished = {{{tex(pub)}}},\n  doi = {{{doi}}}\n}}")
    report["ok"].append(k); time.sleep(0.3)
open(f"{T}/corpus.bib", "w").write("\n\n".join(out) + "\n")
json.dump(dict(report, keymap={k: bkey(k) for k in keys}), open(f"{H}/bib_report.json", "w"), indent=1)
print("verified", len(report["ok"]), "failed", len(report["failed"]), report["failed"][:20])
