"""Build the item sets ONCE (protocol v1.0 with amendments A1-A3): test items (sets.json) and calibration-fit train items
(calib_sets.json). Same code as the set-building part of stage1_lab.py; the lab runner and the API runner both read these
files, so every model sees exactly the same items. usage: make_sets.py <out dir>"""
import subprocess, sys, os, json, time, random, re
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); SEED = 20261124
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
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
# Rebuild mode (Colab, amendment A4): the arXiv query is live and changes every day, so the frozen item list is rebuilt from
# its versioned arXiv IDs, in the saved order, with the same text construction. sets.json must then hash to the saved value.
IDS = os.environ.get('ARXIV_IDS')
if IDS:
    CAT = {'cs.CV':'computer vision','cs.CL':'computational linguistics','cs.RO':'robotics','cs.CR':'cryptography and security',
           'quant-ph':'quantum physics','astro-ph.GA':'astrophysics of galaxies','math.OC':'optimization and control','cond-mat.mtrl-sci':'materials science'}
    ids = [l.strip() for l in open(IDS) if l.strip()]; got = {}; ax = []; skipped_pub = json.load(open(os.environ['ARXIV_SKIPPED']))
    ns = {'a':'http://www.w3.org/2005/Atom','arxiv':'http://arxiv.org/schemas/atom'}
    for i in range(0, len(ids), 100):
        url = 'http://export.arxiv.org/api/query?id_list=' + ','.join(ids[i:i+100]) + '&max_results=100'
        for attempt in range(8):
            try: x = ET.fromstring(urllib.request.urlopen(url, timeout=90, context=SSLCTX).read()); break
            except Exception as ex: log('arxiv retry', attempt, repr(ex)[:80]); time.sleep(30 * (attempt + 1))
        for e in x.findall('a:entry', ns):
            c = e.find('arxiv:primary_category', ns).attrib['term']; k = e.find('a:id', ns).text.split('/abs/')[-1]
            got[k] = dict(id=k, text=(e.find('a:title', ns).text+'. '+e.find('a:summary', ns).text).replace('\n',' '),
                          question='Which research field is this paper from?', options=sorted(CAT.values()), gold=CAT[c],
                          published=e.find('a:published', ns).text)
        time.sleep(3.5)
    missing = [k for k in ids if k not in got]; assert not missing, f'arXiv did not return {missing[:5]}'
    SETS['arxivfresh'] = [got[k] for k in ids]; ax = SETS['arxivfresh']
else:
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
TIER = {'banking77':1,'sst5':1,'boolq':1,'agnews':1,'wildframe':2,'intentgrasp':2,'brighter':2,'arxivfresh':2}
assert not os.path.exists(f'{OUT}/sets.json'), 'sets.json exists: the item sets are built only once'
json.dump(SETS, open(f'{OUT}/sets.json','w')); json.dump(CAL, open(f'{OUT}/calib_sets.json','w'))
meta = dict(built=time.strftime('%Y-%m-%d %H:%M:%S %z'), seed=SEED, pins=PIN, arxiv_skipped_published=skipped_pub,
            arxiv_dates=[min(a['published'] for a in ax), max(a['published'] for a in ax)] if ax else None,
            sizes={k: len(v) for k, v in SETS.items()}, labels={k: len(set(i['gold'] for i in v)) for k, v in SETS.items()},
            calib_sizes={k: len(v) for k, v in CAL.items()})
json.dump(meta, open(f'{OUT}/sets_meta.json','w'), indent=1)
for k,v in SETS.items(): log('SET', k, len(v), 'labels', len(set(i['gold'] for i in v)), 'tier', TIER[k])
log('arXiv-fresh: fetched', len(ax), 'skipped (journal ref or DOI)', len(skipped_pub), 'dates', meta['arxiv_dates'])
