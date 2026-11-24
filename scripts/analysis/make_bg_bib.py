"""Verify background references (arXiv API / doi.org) and write tex/background.bib."""
import json, os, re, time, subprocess, xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(H, "..", "tex")
B = json.load(open(f"{H}/background_refs.json")); out = []; rep = {}
def curl(u, acc=None):
    a = ["curl", "-sL", "--max-time", "40", "-A", "ResearchOS/0.1"] + (["-H", f"Accept: {acc}"] if acc else [])
    return subprocess.run(a + [u], capture_output=True, text=True).stdout
esc = lambda s: re.sub(r"\s+", " ", s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")).strip()
ids = ",".join(B["arxiv"].values()); root = ET.fromstring(curl(f"https://export.arxiv.org/api/query?id_list={ids}&max_results=40"))
ns = {"a": "http://www.w3.org/2005/Atom"}; got = {}
for e in root.findall("a:entry", ns):
    aid = re.sub(r"v\d+$", "", e.find("a:id", ns).text.split("/abs/")[-1])
    got[aid] = (e.find("a:title", ns).text, [a.find("a:name", ns).text for a in e.findall("a:author", ns)], e.find("a:published", ns).text[:4])
for k, aid in B["arxiv"].items():
    if aid not in got: rep[k] = "FAILED"; continue
    t, au, y = got[aid]; rep[k] = t.strip()[:80]
    out.append(f"@misc{{{k},\n  title = {{{{{esc(t)}}}}},\n  author = {{{esc(' and '.join(au))}}},\n  year = {{{y}}},\n  eprint = {{{aid}}},\n  archivePrefix = {{arXiv}},\n  howpublished = {{arXiv:{aid}}}\n}}")
for k, doi in B["doi"].items():
    try: c = json.loads(curl(f"https://doi.org/{doi}", "application/vnd.citationstyles.csl+json"))
    except Exception: rep[k] = "FAILED"; continue
    au = [" ".join(x for x in [a.get("given"), a.get("family")] if x) for a in c.get("author", [])]
    y = c["issued"]["date-parts"][0][0]; ct = c.get("container-title") or ""; ct = ct[0] if isinstance(ct, list) and ct else ct
    rep[k] = c["title"][:80]
    out.append(f"@article{{{k},\n  title = {{{{{esc(c['title'])}}}}},\n  author = {{{esc(' and '.join(au))}}},\n  year = {{{y}}},\n  journal = {{{esc(ct)}}},\n  doi = {{{doi}}}\n}}")
open(f"{T}/background.bib", "w").write("\n\n".join(out) + "\n")
for k, v in rep.items(): print(k, "|", v)
