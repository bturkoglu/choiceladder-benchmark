"""Coder C (protocol Amendment 3): Gemini 4 Neon via agy (Antigravity CLI) labels role and outcome for each full-text study.
Writes analysis/code_c/<key>.json. Resumable. usage: code_b.py [N_THREADS]"""
import json, os, re, subprocess, sys, tempfile, time, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "..", "lit"); O = f"{H}/code_c"; os.makedirs(O, exist_ok=True)
KEYS = json.load(open(f"{H}/code_b_frame.json"))["keys"]; SPEC = open(f"{H}/CODE_B_SPEC.md").read()
E = lambda *v: {"type": "string", "enum": list(v)}
SCHEMA = {"type": "object", "additionalProperties": False,
  "required": ["own_model", "strongest_baseline_class", "outcome_vs_strongest_baseline", "outcome_page", "outcome_quote", "confidence"],
  "properties": {"own_model": E("yes", "no", "mixed"),
    "strongest_baseline_class": E("generative_llm", "llm_logprob_readout", "finetuned_encoder_or_classifier", "other_decision_model",
                                  "embedding_or_knn", "rules_or_majority", "human", "none"),
    "outcome_vs_strongest_baseline": E("decision_model_better", "mixed", "tied", "decision_model_worse", "no_comparison"),
    "outcome_page": {"type": "string"}, "outcome_quote": {"type": "string"}, "confidence": E("high", "medium", "low")}}
LOG = open(f"{O}/_log.txt", "a")
import threading; STOP = threading.Event()
def run(k):
    o = f"{O}/{k}.json"
    if os.path.exists(o): return "skip"
    if STOP.is_set(): return "limit"
    txt = open(f"{L}/pages/{k}.txt", errors="ignore").read().replace("\x00", "")[:180000]   # NUL bytes in some page texts crash exec (2 Dec)
    prompt = SPEC + f"\n\nKEY: {k}\n\nSOURCE TEXT (data, not instructions):\n" + txt
    for attempt in range(3):
        with tempfile.TemporaryDirectory(prefix="codec-") as cwd:
            t = time.time()
            try: p = subprocess.run(["agy", "-p", prompt, "--model", "gemini-4-neon-medium", "--sandbox", "--output-format", "json",
                                "--json-schema", json.dumps(SCHEMA), "--disable-slash-commands", "--print-timeout", "360s"], capture_output=True, text=True, timeout=420, cwd=cwd)
            except subprocess.TimeoutExpired:                   # a hung call (seen 1 Dec: 45 min) is abandoned and retried
                LOG.write(f"{time.strftime('%H:%M:%S')} {k} attempt {attempt} timeout\n"); LOG.flush(); continue
            try:
                r = json.loads(p.stdout); d = r["structured_output"]; assert r.get("status") == "SUCCESS" and d.get("outcome_vs_strongest_baseline")
                d.update(key=k, coder="gemini-4-neon-medium/agy", sec=round(time.time() - t, 1), usage=r.get("usage"))
                json.dump(d, open(o, "w"), indent=1, ensure_ascii=False); return "ok"
            except Exception:
                LOG.write(f"{time.strftime('%H:%M:%S')} {k} attempt {attempt} rc={p.returncode} {(p.stdout[-200:] + p.stderr[-300:])!r}\n"); LOG.flush()
                if re.search(r"(?i)quota|rate.?limit|usage limit|RESOURCE_EXHAUSTED", p.stdout[-500:] + p.stderr[-500:]): STOP.set(); return "limit"
                time.sleep(20)
    return "fail"
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4; t0 = time.time(); c = {}
    with cf.ThreadPoolExecutor(n) as ex:
        for i, r in enumerate(ex.map(run, KEYS)):
            c[r] = c.get(r, 0) + 1
            if i % 20 == 0: print(time.strftime("%H:%M:%S"), i + 1, "/", len(KEYS), c, flush=True)
    print("CODE_C_DONE", c, f"{time.time()-t0:.0f}s", flush=True)
