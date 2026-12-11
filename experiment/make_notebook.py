"""Build the Colab notebook dm_check_stage0.ipynb (stage 0: data schemas + model smoke tests on TRAIN items only)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s})

md("# DM survey: independent check, STAGE 0 (smoke test)\nTrain/dev items only. No test-set prediction is made in this notebook. "
   "Outputs are printed and kept in `/content/dm_experiment/stage0/`.")
code("""import subprocess, sys, os, json, time
print(subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv'],capture_output=True,text=True).stdout)
OUT='/content/dm_experiment/stage0'; os.makedirs(OUT, exist_ok=True)
LOG=open(f'{OUT}/log.txt','a')
def log(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\\n'); LOG.flush()
log('start', time.strftime('%Y-%m-%d %H:%M:%S'))""")
code("""%%capture install_out
!pip install -q -U "datasets>=3" "transformers>=4.57" peft accelerate
!pip install -q laya bev-decisions "decider-ai>=1.10.0" typesafe-sdk
""")
code("""print(install_out.stdout[-3000:]); print(install_out.stderr[-3000:])
import importlib
for m in ['laya','bev','decider','typesafe_sdk','transformers','torch','datasets']:
    try: mod=importlib.import_module(m); log('OK', m, getattr(mod,'__version__','?'))
    except Exception as e: log('FAIL', m, repr(e)[:300])""")
md("## 1. Dataset schemas (train/validation splits only)")
code("""from datasets import load_dataset
SPECS = {
 'banking77': ('PolyAI/banking77', None, 'train'),
 'sst5': ('SetFit/sst5', None, 'train'),
 'boolq': ('google/boolq', None, 'train'),
 'agnews': ('fancyzhx/ag_news', None, 'train'),
 'wildframe': ('gililior/WildFrame', None, None),
 'intentgrasp': ('yuweiyin/IntentGrasp', None, None),
 'brighter_en': ('brighter-dataset/BRIGHTER-emotion-categories', 'eng', None),
}
schema = {}
for k,(repo,cfg,split) in SPECS.items():
    try:
        ds = load_dataset(repo, cfg) if cfg else load_dataset(repo)
        info = {s: dict(n=len(ds[s]), features=str(ds[s].features)[:600], example=str(ds[s][0])[:500]) for s in ds}
        schema[k] = info; log('DATA OK', k, {s: v['n'] for s,v in info.items()})
    except Exception as e:
        schema[k] = {'error': repr(e)[:500]}; log('DATA FAIL', k, repr(e)[:300])
json.dump(schema, open(f'{OUT}/schemas.json','w'), indent=1, ensure_ascii=False)""")
md("## 2. Model smoke tests on 5 BANKING77 *train* items (raw output format)")
code("""ds = load_dataset('PolyAI/banking77')['train'].shuffle(seed=0).select(range(5))
names = load_dataset('PolyAI/banking77')['train'].features['label'].names
opts = [n.replace('_',' ') for n in names][:10]   # 10 options only for the smoke test
items = [dict(text=r['text'], gold=names[r['label']].replace('_',' ')) for r in ds]
smoke = {}""")
code("""# Laya
try:
    import laya; from laya import Router
    router = Router(preload=False)
    q = {'intent': {'type':'choice','instructions':'Which banking intent does the customer message express?','criteria':{o:o for o in opts}}}
    t=time.time(); r = router.predict({'body': items[0]['text']}, q); dt=time.time()-t
    smoke['laya'] = dict(raw=str(r)[:3000], sec=dt); log('LAYA OK', dt, str(r)[:800])
except Exception as e: smoke['laya']={'error':repr(e)[:1000]}; log('LAYA FAIL', repr(e)[:500])""")
code("""# Beveridge
try:
    import bev
    bm = bev.load('sathiskumarjothi0/Beveridge-Large-C', device='cuda')
    q = {'intent': {'type':'choice','instructions':'Which banking intent does the customer message express?','criteria':{o:o for o in opts}}}
    t=time.time(); r = bm.decide(items[0]['text'], q); dt=time.time()-t
    smoke['beveridge'] = dict(raw=str(r)[:3000], sec=dt); log('BEV OK', dt, str(r)[:800])
except Exception as e: smoke['beveridge']={'error':repr(e)[:1000]}; log('BEV FAIL', repr(e)[:500])""")
code("""# Decider-2B
try:
    from decider.infer import Decider
    d = Decider('Mapika/decider-2b')
    t=time.time(); r = d.decide(items[0]['text'], [{'question':'Which banking intent does the customer message express?','options':opts}]); dt=time.time()-t
    smoke['decider2b'] = dict(raw=str(r)[:3000], sec=dt, attrs=[a for a in dir(r) if not a.startswith('_')][:40]); log('DECIDER OK', dt, str(r)[:800])
except Exception as e: smoke['decider2b']={'error':repr(e)[:1000]}; log('DECIDER FAIL', repr(e)[:500])""")
code("""# Kev-0.8B: serve with the Kev repository in its own environment, query with typesafe_sdk
!git clone -q https://github.com/jaredpalmer/kev.git /content/kev 2>/dev/null; pip -q install uv
import subprocess
srv = subprocess.Popen('cd /content/kev && uv sync --extra serve -q && uv run --extra serve python -m kev.serve --run jaredpalmer/kev-0.8b --port 8008',
                       shell=True, stdout=open(f'{OUT}/kev_serve.log','w'), stderr=subprocess.STDOUT)
import httpx
for i in range(120):
    try: httpx.get('http://127.0.0.1:8008/', timeout=2); break
    except Exception: time.sleep(10)
try:
    from typesafe_sdk import Choice, TypeSafeClient
    c = TypeSafeClient(api_key='local', base_url='http://127.0.0.1:8008', model='kev-latest')
    t=time.time(); r = c.system_one(state=items[0]['text'], questions={'intent': Choice(instructions='Which banking intent does the customer message express?', criteria={o:o for o in opts})}); dt=time.time()-t
    smoke['kev08'] = dict(raw=str(r)[:3000], sec=dt); log('KEV OK', dt, str(r)[:800])
except Exception as e: smoke['kev08']={'error':repr(e)[:1000]}; log('KEV FAIL', repr(e)[:500]); print(open(f'{OUT}/kev_serve.log').read()[-3000:])""")
code("""# Label-string scoring baseline (Qwen3.5-0.8B-Base) on the same 5 items
try:
    import torch; from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained('Qwen/Qwen3.5-0.8B-Base'); lm = AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-0.8B-Base', torch_dtype=torch.bfloat16).cuda().eval()
    def score(text, question, options):
        prefix = f"Text: {text}\\nQuestion: {question}\\nAnswer:"
        p_ids = tok(prefix, return_tensors='pt').input_ids.cuda(); out=[]
        for o in options:
            o_ids = tok(' '+o, return_tensors='pt', add_special_tokens=False).input_ids.cuda()
            ids = torch.cat([p_ids,o_ids],1)
            with torch.no_grad(): lp = torch.log_softmax(lm(ids).logits[0,:-1].float(),-1)
            tgt = ids[0,1:]; tok_lp = lp[torch.arange(len(tgt)),tgt][-o_ids.shape[1]:]
            out.append(tok_lp.mean().item())
        pr = torch.softmax(torch.tensor(out),0).tolist(); return dict(zip(options,pr))
    t=time.time(); r=score(items[0]['text'],'Which banking intent does the customer message express?',opts); dt=time.time()-t
    smoke['qwen08_base_logprob']=dict(raw=str(r)[:2000], sec=dt); log('QWEN OK', dt, sorted(r.items(), key=lambda x:-x[1])[:3])
except Exception as e: smoke['qwen08_base_logprob']={'error':repr(e)[:1000]}; log('QWEN FAIL', repr(e)[:500])""")
code("""json.dump(dict(items=items, options=opts, smoke=smoke), open(f'{OUT}/smoke.json','w'), indent=1, ensure_ascii=False)
log('stage0 done', time.strftime('%Y-%m-%d %H:%M:%S')); print(open(f'{OUT}/log.txt').read())""")
nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
      "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}}, "cells": cells}
json.dump(nb, open(f"{H}/dm_check_stage0.ipynb", "w"), indent=1); print("cells", len(cells))
