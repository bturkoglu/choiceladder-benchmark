"""Hosted decision-model arm (protocol amendment A3): TypeSafe Jev, Gemini Decision 1 or the OpenAI Decisions API, on the SAME
saved items as the lab run (sets.json, calib_sets.json written by stage1_lab.py). Same passes: main, 3 option permutations on the 250-item
subset, label-name swap (SST-5, BRIGHTER), calibration-fit items. Rows are appended as they arrive, so the run can resume.

usage: stage1_api.py --provider typesafe|gemini|openai --sets sets.json --calib calib_sets.json --out DIR [--cap-usd 2.0] [--limit N]
Keys are read from ~/.typesafe_key, ~/.gemini_judge_key (or ~/.gemini_dm_key) and ~/.openai_dm_key and are never printed."""
import argparse, collections, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import httpx

ap = argparse.ArgumentParser()
ap.add_argument("--sets", required=True); ap.add_argument("--calib"); ap.add_argument("--out", required=True)
ap.add_argument("--provider", default="typesafe", choices=["typesafe", "gemini", "openai"])
ap.add_argument("--model"); ap.add_argument("--name"); ap.add_argument("--cap-usd", type=float, default=2.0); ap.add_argument("--usd-per-mtok", type=float)
ap.add_argument("--limit", type=int, default=0); ap.add_argument("--threads", type=int); ap.add_argument("--tpm", type=int, default=0)
A = ap.parse_args()
DEF = {"typesafe": ("jev-1.14.0", "jev114", 0.042, 6, 0), "gemini": ("gemini-decision-1", "geminidec1", 0.10, 2, 45000),
       "openai": ("gpt-6-luna", "gpt6luna", 0.10, 6, 0)}[A.provider]          # model, file name, USD per 1M input tokens, threads, tokens per minute
A.model = A.model or DEF[0]; A.name = A.name or DEF[1]; A.usd_per_mtok = A.usd_per_mtok or DEF[2]; A.threads = A.threads or DEF[3]; A.tpm = A.tpm or DEF[4]
os.makedirs(A.out, exist_ok=True); SEED = 20261124
SETS = json.load(open(A.sets)); CAL = json.load(open(A.calib)) if A.calib else {}
if A.limit: SETS = {k: v[:A.limit] for k, v in SETS.items()}; CAL = {k: v[:A.limit] for k, v in CAL.items()}
def key(*names):
    for n in names:
        p = os.path.expanduser(n)
        if os.path.exists(p): return open(p).read().strip()
    raise SystemExit(f"no key file: {names}")
if A.provider == "typesafe":
    from typesafe_sdk import Choice, TypeSafeClient
    client = TypeSafeClient(api_key=key("~/.typesafe_key"), model=A.model)
elif A.provider == "gemini":
    http = httpx.Client(timeout=120, headers={"x-goog-api-key": key("~/.gemini_dm_key", "~/.gemini_judge_key")})
else:
    http = httpx.Client(timeout=120, headers={"Authorization": "Bearer " + key("~/.openai_dm_key")})
LOG = open(f"{A.out}/log_{A.name}.txt", "a"); lock = threading.Lock(); spent = {"tok": 0, "calls": 0}
def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# --- identical to stage1_lab.py (same subsets, same permutations) ---
def strat(items, n=500, seed=SEED):
    by = collections.defaultdict(list)
    for it in items: by[it['gold']].append(it)
    rng = random.Random(seed); keys = sorted(by); [rng.shuffle(by[k]) for k in keys]
    out = []; i = 0
    while len(out) < min(n, len(items)):
        k = keys[i % len(keys)]
        if by[k]: out.append(by[k].pop())
        i += 1
    rng.shuffle(out); return out
def perm_subset(items, n=250): return strat(items, n=n, seed=SEED+7)
def permute(options, seed): o = list(options); random.Random(seed).shuffle(o); return o
SWAP_SETS = ['sst5', 'brighter']
# ---------------------------------------------------------------------

class CapReached(Exception): pass
window = {"t": time.time(), "tok": 0}
def pace(est):
    """Tokens-per-minute limit (Gemini free tier: 50,000 input tokens per minute)."""
    if not A.tpm: return
    while True:
        with lock:
            now = time.time()
            if now - window["t"] >= 60: window["t"] = now; window["tok"] = 0
            if window["tok"] + est <= A.tpm: window["tok"] += est; return
            wait = 60 - (now - window["t"])
        time.sleep(max(1.0, wait))
def call(text, q, opts, defs):
    """Provider call -> (probabilities over opts, model id that answered, input tokens)."""
    if A.provider == "typesafe":
        r = client.system_one(state=text, questions={'q': Choice(instructions=q, criteria={o: (defs or {}).get(o, o) for o in opts})})
        a = r.answers['q']; d = a.model_dump() if hasattr(a, 'model_dump') else dict(a)
        return {k: float(v) for k, v in (d.get('probabilities') or {}).items()}, getattr(r, 'model', None), int(getattr(getattr(r, 'usage', None), 'input_tokens', 0) or 0)
    if A.provider == "gemini":
        # The API accepts option names of at most 128 characters. A longer name is sent shortened to 120 characters plus
        # "..." and a counter if needed; its full text stays in the description. Shorter names are sent unchanged.
        key = {}
        for o in opts:
            k = o if len(o) <= 128 else o[:120] + "..."
            while k in key.values(): k = k[:-1] + "+"
            key[o] = k
        back = {k: o for o, k in key.items()}
        r = http.post("https://generativelanguage.googleapis.com/v1beta/decisions", json={"model": A.model, "input": [{"type": "text", "text": text}],
              "questions": {"q": {"type": "choice", "instructions": q, "criteria": {key[o]: (defs or {}).get(o, o) for o in opts}}}})
        d = r.json()
        if "answers" not in d:
            err = RuntimeError(f"{r.status_code} {str(d.get('error'))[:200]}"); err.no_retry = r.status_code == 400; raise err
        return {back[k]: float(v) for k, v in d["answers"]["q"]["probabilities"].items()}, d.get("model", A.model), int(d.get("usage", {}).get("total_input_tokens", 0))
    r = http.post("https://api.openai.com/v1/decisions", json={"model": A.model, "input": text, "questions": [{"type": "choice", "name": "q", "instructions": q,
          "choices": [({"value": o, "description": defs[o]} if defs else {"value": o}) for o in opts]}]})
    d = r.json()
    if "answers" not in d: raise RuntimeError(f"{r.status_code} {str(d.get('error'))[:200]}")
    if d["answers"][0].get("type") == "refusal":            # the service declined to answer: recorded as a refusal, not retried
        return None, d.get("model", A.model), int(d.get("usage", {}).get("input_tokens", 0))
    return {x["value"]: float(x["probability"]) for x in d["answers"][0]["probabilities"]}, d.get("model", A.model), int(d.get("usage", {}).get("input_tokens", 0))
def ask(text, q, opts, defs=None):
    """One request. Returns (probabilities over opts, seconds, model id that answered, input tokens)."""
    if spent["tok"] * A.usd_per_mtok / 1e6 > A.cap_usd: raise CapReached()
    last = None; est = int(1.4 * (len(text) + len(q) + sum(len(o) + len((defs or {}).get(o, o)) for o in opts)) / 4) + 60
    for attempt in range(6):
        try:
            pace(est); t = time.time(); p, mid, tok = call(text, q, opts, defs); dt = time.time() - t
            with lock: spent["tok"] += tok; spent["calls"] += 1; window["tok"] += max(0, tok - est)
            return p, dt, mid, tok
        except Exception as ex:
            last = ex
            if getattr(ex, "no_retry", False): break          # a rejected request (HTTP 400) is not retried
            time.sleep(min(65, 3 * 2 ** attempt))
    raise last

def jobs_for(s):
    J = [('main', it, it['options'], None) for it in SETS[s]]
    for it in perm_subset(SETS[s]):
        for sd in (1, 2, 3): J.append((f'perm{sd}', it, permute(it['options'], sd), None))
    if s in SWAP_SETS:
        for it in perm_subset(SETS[s]):
            codes = {o: f'OPTION_{chr(65+i)}' for i, o in enumerate(it['options'])}; defs = {c: o for o, c in codes.items()}
            J.append(('swap', it, list(codes.values()), defs))
    for it in CAL.get(s, []): J.append(('calib', it, it['options'], None))
    return J

def run_set(s):
    final = f"{A.out}/{A.name}__{s}.jsonl"; part = final + ".part"
    if os.path.exists(final): return
    have = set()
    if os.path.exists(part):
        for l in open(part):
            r = json.loads(l)
            if 'error' not in r: have.add((r['kind'], r['id']))
    J = [j for j in jobs_for(s) if (j[0], j[1]['id']) not in have]; f = open(part, "a"); t0 = time.time()
    def one(j):
        kind, it, opts, defs = j
        try:
            p, dt, mid, tok = ask(it['text'], it['question'], opts, defs); pc = max(p, key=p.get) if p else None
            row = dict(id=it['id'], gold=it['gold'], pred=(defs.get(pc, pc) if defs else pc), kind=kind, sec=dt, model=mid, input_tokens=tok)
            if p is None: row['refusal'] = True
            elif kind in ('main', 'calib'): row['probs'] = p
        except CapReached: raise
        except Exception as ex: row = dict(id=it['id'], gold=it['gold'], error=repr(ex)[:300], kind=kind)
        with lock: f.write(json.dumps(row) + "\n"); f.flush()
        return row
    main = [j for j in J if j[0] == 'main']; rest = [j for j in J if j[0] != 'main']
    for j in main: one(j)                                   # sequential, so that 'sec' is one clean round trip per decision
    with ThreadPoolExecutor(A.threads) as ex: list(ex.map(one, rest))
    f.close(); rows = [json.loads(l) for l in open(part)]
    best = {}
    for r in rows:                                          # keep the last successful row per (kind, id)
        k = (r['kind'], r['id'])
        if k not in best or 'error' in best[k]: best[k] = r
    with open(final, "w") as g:
        for r in best.values(): g.write(json.dumps(r) + "\n")
    os.remove(part); ok = [r for r in best.values() if r['kind'] == 'main' and 'error' not in r]     # a refusal counts as a wrong answer
    acc = sum(r['pred'] == r['gold'] for r in ok) / len(ok) if ok else float('nan')
    log(f"DONE {A.name} {s}: acc={acc:.3f} n={len(ok)} refusals={sum(1 for r in best.values() if r.get('refusal'))} err={sum(1 for r in best.values() if 'error' in r)} rows={len(best)} "
        f"{time.time()-t0:.0f}s | total calls {spent['calls']} tokens {spent['tok']} cost ${spent['tok']*A.usd_per_mtok/1e6:.3f}")

log(f"start {A.name} model={A.model} sets={list(SETS)} cap=${A.cap_usd}")
try:
    for s in SETS: run_set(s)
    log("finished")
except CapReached:
    log(f"STOPPED: spend cap ${A.cap_usd} reached after {spent['calls']} calls"); sys.exit(2)
