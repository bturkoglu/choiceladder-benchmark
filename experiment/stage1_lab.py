# Stage 1 runner for the lab RTX 5090 (protocol v1.0 + amendments A1 and A2, 2026-12-01). Derived from stage1_cells.py (Colab). Cells are separated by '# %%'.
# %%
import subprocess, sys, os, json, time, random, re, glob, shutil
OUT = os.environ.get('DM_OUT', '/mnt/d/dmexp/out'); os.makedirs(OUT, exist_ok=True)
GPU = subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],capture_output=True,text=True).stdout.strip()
LOG = open(f'{OUT}/log.txt','a')
def log(*a):
    s = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s+'\n'); LOG.flush()
log('stage1 start; GPU:', GPU)
SEED = 20261124
# %%
log('packages:', subprocess.run('pip freeze', shell=True, capture_output=True, text=True).stdout.replace(chr(10), ' '))
# %%
import collections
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

LIMIT = int(os.environ.get('DM_LIMIT', '0'))   # smoke test only: N TRAIN items of each Tier 1 set, every code path, no test item is touched
if not LIMIT:
    # the item sets are built once by make_sets.py; every arm (lab models and hosted APIs) reads the same two files
    assert os.path.exists(f'{OUT}/sets.json') and os.path.exists(f'{OUT}/calib_sets.json'), 'copy sets.json and calib_sets.json (make_sets.py) into the output folder first'
    SETS = json.load(open(f'{OUT}/sets.json')); CAL = json.load(open(f'{OUT}/calib_sets.json')); log('item sets loaded from', OUT)
else:
    from datasets import load_dataset
    import collections, urllib.request, xml.etree.ElementTree as ET
    import ssl
    try:
        import certifi; SSLCTX = ssl.create_default_context(cafile=certifi.where())   # some Python builds ship without a CA bundle
    except Exception: SSLCTX = None
    PIN = {'PolyAI/banking77':'1846984189f2bc0ac51c6fc3a600fa9e1714e0c6','SetFit/sst5':'e51bdcd8cd3a30da231967c1a249ba59361279a3',
           'google/boolq':'35b264d03638db9f4ce671b711558bf7ff0f80d5','fancyzhx/ag_news':'eb185aade064a813bc0b7f42de02595523103ca4',
           'gililior/WildFrame':'8c21fe356d5020f796f83afaa8af1cb405e7bbc6','yuweiyin/IntentGrasp':'f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6',
           'brighter-dataset/BRIGHTER-emotion-categories':'419566ac8f46f951b51584be36c13e5363008144'}
    Q = 'Which option best describes the text?'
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
    def ld(repo, *a, **k):
        # A1.2: load the pinned snapshot from the local cache (works offline); the revision is the SHA in PIN / pins.txt
        from huggingface_hub import snapshot_download
        return load_dataset(snapshot_download(repo, revision=PIN[repo], repo_type='dataset'), *a, **k)
    SETS = {}
    d = ld('PolyAI/banking77')['test']; names = [n.replace('_',' ') for n in d.features['label'].names]
    SETS['banking77'] = strat([dict(id=f'b{i}', text=r['text'], question=Q, options=names, gold=names[r['label']]) for i,r in enumerate(d)])
    d = ld('SetFit/sst5')['test']; L5 = ['very negative','negative','neutral','positive','very positive']
    SETS['sst5'] = strat([dict(id=f's{i}', text=r['text'], question=Q, options=L5, gold=L5[r['label']]) for i,r in enumerate(d)])
    d = ld('google/boolq')['validation']
    SETS['boolq'] = strat([dict(id=f'q{i}', text=r['passage'], question=r['question'].rstrip('?')+'?', options=['yes','no'], gold='yes' if r['answer'] else 'no') for i,r in enumerate(d)])
    d = ld('fancyzhx/ag_news')['test']; LA = ['world','sports','business','science and technology']
    SETS['agnews'] = strat([dict(id=f'a{i}', text=r['text'], question=Q, options=LA, gold=LA[r['label']]) for i,r in enumerate(d)])
    d = ld('gililior/WildFrame')['train']; rows = [r for r in d if (r['majority_confidence'] or 0) >= 0.8 and r['majority_sentiment']]
    LW = sorted({r['majority_sentiment'] for r in rows})
    SETS['wildframe'] = strat([dict(id=f'w{r["sentence_id"]}', text=r['reframed_sentence'], question=Q, options=LW, gold=r['majority_sentiment']) for r in rows])
    d = ld('yuweiyin/IntentGrasp', 'gem')['test']; bad = re.compile(r'banking|clinc|massive|hwu', re.I); its = []
    for r in d:
        m = r['metadata']
        if m.get('intent_type') != 'single' or bad.search(str(m.get('original_task',''))): continue
        its.append(dict(id=r['id'], text=r['context'], question=r['question'], options=list(r['options']), gold=r['options'][r['answer_index'][0]], task=m.get('original_task')))
    SETS['intentgrasp'] = strat(its, seed=SEED) if len(set(i['gold'] for i in its)) < 200 else random.Random(SEED).sample(its, min(500, len(its)))
    d = ld('brighter-dataset/BRIGHTER-emotion-categories', 'eng')['test']; E5 = ['anger','fear','joy','sadness','surprise']
    SETS['brighter'] = strat([dict(id=r['id'], text=r['text'], question='Which emotion does the text express?', options=E5, gold=[e for e in E5 if r[e]==1][0])
                              for r in d if sum(1 for e in E5 if r[e]==1) == 1])
    # arXiv-fresh: first posted from 2026-11-24
    CAT = {'cs.CV':'computer vision','cs.CL':'computational linguistics','cs.RO':'robotics','cs.CR':'cryptography and security',
           'quant-ph':'quantum physics','astro-ph.GA':'astrophysics of galaxies','math.OC':'optimization and control','cond-mat.mtrl-sci':'materials science'}
    ax = []; skipped_pub = []
    for c in CAT:
        url = f'http://export.arxiv.org/api/query?search_query=cat:{c}+AND+submittedDate:[202611240000+TO+202612312359]&max_results=200&sortBy=submittedDate'
        try:
            x = ET.fromstring(urllib.request.urlopen(url, timeout=60, context=SSLCTX).read()); ns = {'a':'http://www.w3.org/2005/Atom','arxiv':'http://arxiv.org/schemas/atom'}
            for e in x.findall('a:entry', ns):
                prim = e.find('arxiv:primary_category', ns).attrib['term']
                if prim != c: continue
                if e.find('arxiv:journal_ref', ns) is not None or e.find('arxiv:doi', ns) is not None: skipped_pub.append(e.find('a:id', ns).text.split('/abs/')[-1]); continue
                ax.append(dict(id=e.find('a:id', ns).text.split('/abs/')[-1], text=(e.find('a:title', ns).text+'. '+e.find('a:summary', ns).text).replace('\n',' '),
                               question='Which research field is this paper from?', options=sorted(CAT.values()), gold=CAT[c],
                               published=e.find('a:published', ns).text))
        except Exception as ex: log('arxiv fail', c, repr(ex)[:200])
        time.sleep(3.5)
    ax = [a for a in ax if a['published'] >= '2026-11-24']
    SETS['arxivfresh'] = strat(ax)
    # A2.2: calibration-fit items (train splits of the Tier 1 sets; never used for accuracy)
    CAL = {}
    d = ld('PolyAI/banking77')['train']; CAL['banking77'] = strat([dict(id=f'bt{i}', text=r['text'], question=Q, options=names, gold=names[r['label']]) for i,r in enumerate(d)], n=300, seed=SEED+13)
    d = ld('SetFit/sst5')['train']; CAL['sst5'] = strat([dict(id=f'st{i}', text=r['text'], question=Q, options=L5, gold=L5[r['label']]) for i,r in enumerate(d)], n=300, seed=SEED+13)
    d = ld('google/boolq')['train']; CAL['boolq'] = strat([dict(id=f'qt{i}', text=r['passage'], question=r['question'].rstrip('?')+'?', options=['yes','no'], gold='yes' if r['answer'] else 'no') for i,r in enumerate(d)], n=300, seed=SEED+13)
    d = ld('fancyzhx/ag_news')['train'].select(range(20000)); CAL['agnews'] = strat([dict(id=f'at{i}', text=r['text'], question=Q, options=LA, gold=LA[r['label']]) for i,r in enumerate(d)], n=300, seed=SEED+13)
if LIMIT: SETS = {k: v[:LIMIT] for k, v in CAL.items()}; CAL = {}
TIER = {'banking77':1,'sst5':1,'boolq':1,'agnews':1,'wildframe':2,'intentgrasp':2,'brighter':2,'arxivfresh':2}
if LIMIT: json.dump(SETS, open(f'{OUT}/sets.json','w')); json.dump(CAL, open(f'{OUT}/calib_sets.json','w'))
for k,v in SETS.items(): log('SET', k, len(v), 'labels', len(set(i['gold'] for i in v)))
# %%
import torch, numpy as np
def perm_subset(items, n=250): return strat(items, n=n, seed=SEED+7)
def permute(options, seed): o = list(options); random.Random(seed).shuffle(o); return o
def record(name, setname, rows):
    with open(f'{OUT}/{name}__{setname}.jsonl','w') as f:
        for r in rows: f.write(json.dumps(r)+'\n')
def done(name, setname): return os.path.exists(f'{OUT}/{name}__{setname}.jsonl')
SWAP_SETS = ['sst5','brighter']
def run_model(name, fn, sets=None, perms=True):
    """fn(text, question, options, defs=None) -> dict option->prob. Main pass in dataset option order, 3 permutations and
    (SST-5, BRIGHTER) a label-name swap on 250 items: options become neutral codes, defs maps code -> original name."""
    for s in (sets or SETS):
        if done(name, s): continue
        rows = []
        for it in SETS[s][:0 if LIMIT else 20]:   # A1.3 latency warm-up, not recorded
            try: fn(it['text'], it['question'], it['options'])
            except Exception: pass
        t0 = time.time()
        for it in SETS[s]:
            try:
                t = time.time(); p = fn(it['text'], it['question'], it['options']); dt = time.time() - t
                pred = max(p, key=p.get) if p else None
                rows.append(dict(id=it['id'], gold=it['gold'], pred=pred, probs=p, sec=dt, kind='main'))
            except Exception as ex: rows.append(dict(id=it['id'], gold=it['gold'], error=repr(ex)[:300], kind='main'))
        for it in CAL.get(s, []):   # A2.2 calibration-fit pass (train items)
            try: p = fn(it['text'], it['question'], it['options']); rows.append(dict(id=it['id'], gold=it['gold'], pred=max(p, key=p.get) if p else None, probs=p, kind='calib'))
            except Exception as ex: rows.append(dict(id=it['id'], gold=it['gold'], error=repr(ex)[:200], kind='calib'))
        if perms:
            for it in perm_subset(SETS[s]):
                for sd in (1,2,3):
                    try: p = fn(it['text'], it['question'], permute(it['options'], sd)); rows.append(dict(id=it['id'], gold=it['gold'], pred=max(p, key=p.get), kind=f'perm{sd}'))
                    except Exception as ex: rows.append(dict(id=it['id'], error=repr(ex)[:200], kind=f'perm{sd}'))
        if s in SWAP_SETS:
            for it in perm_subset(SETS[s]):
                codes = {o: f'OPTION_{chr(65+i)}' for i,o in enumerate(it['options'])}; defs = {c: o for o,c in codes.items()}
                try:
                    p = fn(it['text'], it['question'], list(codes.values()), defs); pc = max(p, key=p.get)
                    rows.append(dict(id=it['id'], gold=it['gold'], pred=defs.get(pc, pc), kind='swap'))
                except Exception as ex: rows.append(dict(id=it['id'], error=repr(ex)[:200], kind='swap'))
        record(name, s, rows); ok = [r for r in rows if r['kind']=='main' and r.get('pred')]
        log(f'DONE {name} {s}: acc={np.mean([r["pred"]==r["gold"] for r in ok]) if ok else float("nan"):.3f} n={len(ok)} err={sum(1 for r in rows if "error" in r)} {time.time()-t0:.0f}s')
# %%
# Laya (own code, defaults)
import laya
from laya import Router
router = Router(preload=True)
def laya_fn(text, q, opts, defs=None):
    r = router.predict({'text': text}, {'q': {'type':'choice','instructions':q,'criteria':{o:(defs or {}).get(o,o) for o in opts}}})
    a = r['answers']['q']; return {k: float(v) for k,v in (a.get('probabilities') or a.get('probs') or {}).items()}
run_model('laya', laya_fn); del router; torch.cuda.empty_cache()
# %%
import bev
bm = bev.load('sathiskumarjothi0/Beveridge-Large-C', device='cuda')
def bev_fn(text, q, opts, defs=None):
    a = bm.decide(text, {'q': {'type':'choice','instructions':q,'criteria':{o:(defs or {}).get(o,o) for o in opts}}})['q']
    return {k: float(v) for k,v in a['probabilities'].items()}
run_model('beveridge', bev_fn); del bm; torch.cuda.empty_cache()
# %%
from decider.infer import Decider
dd = Decider('Mapika/decider-2b')
def dec_fn(text, q, opts, defs=None):
    qq = q if not defs else q + ' Options: ' + '; '.join(f'{o} = {defs[o]}' for o in opts)
    a = dd.decide(text, [{'question': qq, 'options': opts}])[0]; return {k: float(v) for k,v in a['probs'].items()}
run_model('decider2b', dec_fn); del dd; torch.cuda.empty_cache()
# %%
import httpx
from typesafe_sdk import Choice, TypeSafeClient
if not os.path.exists('/root/dmexp/kev'): subprocess.run('git clone -q https://github.com/jaredpalmer/kev.git /root/dmexp/kev && cd /root/dmexp/kev && git checkout -q 65b1e763943ace53fd3a4aae00d8d08dbd849772', shell=True)
def kev_run(repo, name, port):
    srv = subprocess.Popen(f'cd /root/dmexp/kev && uv sync --extra serve -q && uv run --extra serve python -m kev.serve --run {repo} --port {port}', shell=True,
                           stdout=open(f'{OUT}/{name}_serve.log','w'), stderr=subprocess.STDOUT)
    for i in range(180):
        try: httpx.get(f'http://127.0.0.1:{port}/', timeout=2); break
        except Exception: time.sleep(10)
    c = TypeSafeClient(api_key='local', base_url=f'http://127.0.0.1:{port}', model='kev-latest')
    def fn(text, q, opts, defs=None):
        r = c.system_one(state=text, questions={'q': Choice(instructions=q, criteria={o:(defs or {}).get(o,o) for o in opts})})
        a = r.answers['q']; d = a.model_dump() if hasattr(a,'model_dump') else dict(a)
        p = d.get('probabilities') or d.get('probs') or {}
        if not p and d.get('choice'): p = {d['choice']: float(d.get('confidence') or 1.0)}
        return {k: float(v) for k,v in p.items()}
    t = 'Kev usage check: '+str(c.system_one(state='test', questions={'q': Choice(instructions='Is this a test?', criteria={'yes':'yes','no':'no'})}))[:600]; log(t)
    run_model(name, fn); srv.terminate(); subprocess.run(f'pkill -f "kev.serve --run {repo}"', shell=True); time.sleep(10)
kev_run('jaredpalmer/kev-0.8b', 'kev08', 8008)
kev_run('jaredpalmer/kev-4b', 'kev4', 8009)
# %%
from transformers import AutoTokenizer, AutoModelForCausalLM
def qwen_scorer(repo, chat):
    tok = AutoTokenizer.from_pretrained(repo); lm = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.bfloat16).cuda().eval()
    tok.padding_side = 'right'
    trunk = lm.base_model; out_head = lm.get_output_embeddings()
    with torch.no_grad():   # self-check: body + output layer must reproduce the model's own logits
        t_ = tok('Text: a short test. Answer: yes', return_tensors='pt').input_ids.cuda()
        diff = (lm(t_).logits.float() - out_head(trunk(t_).last_hidden_state).float()).abs().max().item()
    log('logit self-check', repo, 'max abs diff', round(diff, 5)); assert diff < 0.05, diff
    def fn(text, q, opts, defs=None):
        body = f'Text: {text}\nQuestion: {q}\nOptions: ' + '; '.join((f'{o} = {defs[o]}' if defs else o) for o in opts) + '\nAnswer:'
        prefix = tok.apply_chat_template([{'role':'user','content':body}], add_generation_prompt=True, enable_thinking=False, tokenize=False) if chat else body
        p_ids = tok(prefix, add_special_tokens=False).input_ids; scores = []
        for i in range(0, len(opts), 32):
            chunk = opts[i:i+32]; seqs = [p_ids + tok((' ' if not chat else '') + o, add_special_tokens=False).input_ids for o in chunk]
            L = max(map(len, seqs)); ids = torch.full((len(seqs), L), tok.pad_token_id or 0); att = torch.zeros_like(ids)
            for j,s in enumerate(seqs): ids[j,:len(s)] = torch.tensor(s); att[j,:len(s)] = 1
            # Same scores as log_softmax over the full logits, but the output layer is applied only at the option-token
            # positions (the full batch x length x vocabulary tensor does not fit in GPU memory for 77 options).
            with torch.no_grad(): h = trunk(ids.cuda(), attention_mask=att.cuda()).last_hidden_state
            for j,s in enumerate(seqs):
                tgt = torch.tensor(s[len(p_ids):]).cuda(); pos = torch.arange(len(p_ids)-1, len(s)-1).cuda()
                with torch.no_grad(): lp = torch.log_softmax(out_head(h[j, pos]).float(), -1)
                scores.append(lp[torch.arange(len(tgt)).cuda(), tgt].mean().item())
        pr = torch.softmax(torch.tensor(scores), 0).tolist(); return dict(zip(opts, pr))
    return fn, lm, tok
def norm(x): return re.sub(r'[^a-z0-9 ]', '', x.lower()).strip()
def parse_option(txt, options):
    """Exact match after normalisation; otherwise the single longest option named in the text; otherwise None (invalid)."""
    n = norm(txt); exact = [o for o in options if norm(o) == n]
    if exact: return exact[0]
    inside = [o for o in options if norm(o) and re.search(r'(^| )' + re.escape(norm(o)) + r'( |$)', n)]
    top = [o for o in inside if not any(o != p and norm(o) in norm(p) for p in inside)]
    return top[0] if len(top) == 1 else None
def run_generative(name, lm, tok):
    """A2.1: the instruct model answers by greedy text generation (no log-probabilities); the text is parsed to an option."""
    for s in SETS:
        if done(name, s): continue
        rows = []; t0 = time.time()
        for j, it in enumerate(SETS[s][:0 if LIMIT else 20] + SETS[s]):
            try:
                body = f"Text: {it['text']}\nQuestion: {it['question']}\nOptions: " + '; '.join(it['options']) + '\nAnswer with exactly one option from the list and nothing else.'
                enc = tok.apply_chat_template([{'role':'user','content':body}], add_generation_prompt=True, enable_thinking=False, tokenize=False)
                ids = tok(enc, add_special_tokens=False, return_tensors='pt').input_ids.cuda(); t = time.time()
                with torch.no_grad(): out = lm.generate(ids, max_new_tokens=24, do_sample=False)
                dt = time.time() - t; txt = tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
                pred = parse_option(txt, it['options'])
                if (LIMIT or j >= 20): rows.append(dict(id=it['id'], gold=it['gold'], pred=pred, text=txt[:200], valid=pred is not None, sec=dt, kind='main'))
            except Exception as ex:
                if (LIMIT or j >= 20): rows.append(dict(id=it['id'], gold=it['gold'], error=repr(ex)[:300], kind='main'))
        record(name, s, rows); ok = [r for r in rows if 'error' not in r]
        log(f'DONE {name} {s}: acc={np.mean([r["pred"]==r["gold"] for r in ok]) if ok else float("nan"):.3f} valid={np.mean([r["valid"] for r in ok]) if ok else float("nan"):.3f} n={len(ok)} err={len(rows)-len(ok)} {time.time()-t0:.0f}s')
for repo, name, chat in [('Qwen/Qwen3.5-0.8B-Base','qwen08base',False),('Qwen/Qwen3.5-0.8B','qwen08inst',True),('Qwen/Qwen3.5-2B-Base','qwen2base',False),
                         ('Qwen/Qwen3.5-2B','qwen2inst',True),('Qwen/Qwen3.5-4B-Base','qwen4base',False),('Qwen/Qwen3.5-4B','qwen4inst',True)]:
    if all(done(name, s) for s in SETS) and (not chat or all(done(name+'_gen', s) for s in SETS)): continue
    fn, lm, tok = qwen_scorer(repo, chat); run_model(name, fn)
    if chat: run_generative(name+'_gen', lm, tok)
    del lm; torch.cuda.empty_cache()
# %%
from transformers import pipeline
zs = pipeline('zero-shot-classification', model='MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli', device=0)
def nli_fn(text, q, opts, defs=None):
    labs = [(defs or {}).get(o,o) for o in opts]; back = dict(zip(labs, opts))
    r = zs(text, candidate_labels=labs, hypothesis_template='This example is about {}.', multi_label=False)
    return {back[l]: float(x) for l,x in zip(r['labels'], r['scores'])}
run_model('deberta_nli', nli_fn); del zs; torch.cuda.empty_cache()
# %%
log('stage1 finished')
