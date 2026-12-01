"""Hosted decision-model arm (protocol amendment A3): TypeSafe Jev through the public API, on the SAME saved items as the
lab run (sets.json, calib_sets.json written by stage1_lab.py). Same passes: main, 3 option permutations on the 250-item
subset, label-name swap (SST-5, BRIGHTER), calibration-fit items. Rows are appended as they arrive, so the run can resume.

usage: stage1_api.py --sets sets.json --calib calib_sets.json --out DIR [--model jev-1.14.0] [--cap-usd 2.0] [--limit N]
The API key is read from ~/.typesafe_key and never printed."""
import argparse, collections, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from typesafe_sdk import Choice, TypeSafeClient

ap = argparse.ArgumentParser()
ap.add_argument("--sets", required=True); ap.add_argument("--calib"); ap.add_argument("--out", required=True)
ap.add_argument("--model", default="jev-1.14.0"); ap.add_argument("--name", default="jev114")
ap.add_argument("--cap-usd", type=float, default=2.0); ap.add_argument("--usd-per-mtok", type=float, default=0.042)
ap.add_argument("--limit", type=int, default=0); ap.add_argument("--threads", type=int, default=6)
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True); SEED = 20261124
SETS = json.load(open(A.sets)); CAL = json.load(open(A.calib)) if A.calib else {}
if A.limit: SETS = {k: v[:A.limit] for k, v in SETS.items()}; CAL = {k: v[:A.limit] for k, v in CAL.items()}
client = TypeSafeClient(api_key=open(os.path.expanduser("~/.typesafe_key")).read().strip(), model=A.model)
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
def ask(text, q, opts, defs=None):
    """One request. Returns (probabilities over opts, seconds, model id that answered, input tokens)."""
    if spent["tok"] * A.usd_per_mtok / 1e6 > A.cap_usd: raise CapReached()
    last = None
    for attempt in range(4):
        try:
            t = time.time()
            r = client.system_one(state=text, questions={'q': Choice(instructions=q, criteria={o: (defs or {}).get(o, o) for o in opts})})
            dt = time.time() - t; a = r.answers['q']; d = a.model_dump() if hasattr(a, 'model_dump') else dict(a)
            p = {k: float(v) for k, v in (d.get('probabilities') or {}).items()}
            u = getattr(r, 'usage', None); tok = int(getattr(u, 'input_tokens', 0) or 0)
            with lock: spent["tok"] += tok; spent["calls"] += 1
            return p, dt, getattr(r, 'model', None), tok
        except Exception as ex:
            last = ex; time.sleep(2 + 4 * attempt)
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
            if kind in ('main', 'calib'): row['probs'] = p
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
    os.remove(part); ok = [r for r in best.values() if r['kind'] == 'main' and r.get('pred')]
    acc = sum(r['pred'] == r['gold'] for r in ok) / len(ok) if ok else float('nan')
    log(f"DONE {A.name} {s}: acc={acc:.3f} n={len(ok)} err={sum(1 for r in best.values() if 'error' in r)} rows={len(best)} "
        f"{time.time()-t0:.0f}s | total calls {spent['calls']} tokens {spent['tok']} cost ${spent['tok']*A.usd_per_mtok/1e6:.3f}")

log(f"start {A.name} model={A.model} sets={list(SETS)} cap=${A.cap_usd}")
try:
    for s in SETS: run_set(s)
    log("finished")
except CapReached:
    log(f"STOPPED: spend cap ${A.cap_usd} reached after {spent['calls']} calls"); sys.exit(2)
