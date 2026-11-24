"""Download open-access full texts of included records (lit/included.json).
arXiv: https://arxiv.org/pdf/<id> (3 s apart). Zenodo: record API, largest PDF. Other: OpenAlex best_oa_location pdf_url.
Only legal open-access copies; no proxies, no shadow libraries. Writes lit/pdfs/<key>.pdf and lit/manifest.jsonl."""
import hashlib, json, os, subprocess, time, urllib.parse
os.chdir(os.path.dirname(os.path.abspath(__file__)))
INC = json.load(open("included.json")); os.makedirs("pdfs", exist_ok=True)
done = {json.loads(l)["key"] for l in open("manifest.jsonl")} if os.path.exists("manifest.jsonl") else set()
UA = "Mozilla/5.0 (academic literature review)"
def get(url, out):
    p = subprocess.run(["curl", "-sL", "--max-time", "240", "-A", UA, "-o", out, "-w", "%{http_code}", url],
                       capture_output=True, text=True); return p.stdout
def is_pdf(p): return os.path.exists(p) and open(p, "rb").read(5) == b"%PDF-"
for r in INC:
    key = r["key"]
    if key in done: continue
    out = f"pdfs/{key.replace('/', '_')}.pdf"; url = None; code = ""
    if key.startswith("arxiv_"):
        url = f"https://arxiv.org/pdf/{key[6:]}"; code = get(url, out); time.sleep(3)
    elif key.startswith("zenodo_"):
        meta = subprocess.run(["curl", "-sL", "--max-time", "60", f"https://zenodo.org/api/records/{key[7:]}"],
                              capture_output=True, text=True).stdout
        try: files = [f for f in json.loads(meta).get("files", []) if f["key"].lower().endswith(".pdf")]
        except Exception: files = []
        if files:
            url = sorted(files, key=lambda f: -f["size"])[0]["links"]["self"]; code = get(url, out)
        time.sleep(1)
    else:
        doi = r.get("doi") or ""
        if doi:
            meta = subprocess.run(["curl", "-s", "--max-time", "60", "https://api.openalex.org/works/doi:" + urllib.parse.quote(doi)],
                                  capture_output=True, text=True).stdout
            try:
                w = json.loads(meta); loc = w.get("best_oa_location") or {}
                url = loc.get("pdf_url")
            except Exception: url = None
            if url: code = get(url, out)
        time.sleep(1)
    ok = is_pdf(out)
    rec = {"key": key, "title": r.get("title"), "date": r.get("date"), "url": url, "http": code,
           "status": "ok" if ok else ("no_pdf" if not url else "fail"),
           "bytes": os.path.getsize(out) if ok else 0,
           "sha256": hashlib.sha256(open(out, "rb").read()).hexdigest() if ok else None}
    if not ok and os.path.exists(out): os.remove(out)
    open("manifest.jsonl", "a").write(json.dumps(rec) + "\n"); print(rec["status"], key, flush=True)
