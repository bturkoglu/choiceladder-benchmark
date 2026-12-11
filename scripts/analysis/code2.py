"""Second-pass categorical coding of extracts in batches with a tool-less Opus worker. Output: analysis/code2/<key>.json"""
import json,glob,os,re,subprocess,sys,concurrent.futures as cf
H=os.path.dirname(os.path.abspath(__file__)); L=os.path.join(H,"..","lit"); O=os.path.join(H,"code2"); os.makedirs(O,exist_ok=True)
dd=json.load(open(f"{H}/dedup.json")); drop={k for g in dd["groups"] for k in g["others"]}|set(dd["artifacts_only"])|set(dd.get("prior_syntheses",[]))
R=[json.load(open(f)) for f in sorted(glob.glob(f"{L}/extract/*.json"))]
R=[r for r in R if r.get("is_decision_model_study") is True and r["key"] not in drop and not os.path.exists(f"{O}/{r['key']}.json")]
F=["key","title","authors","doc_type","decision_models","readout","construction","domain","tasks_benchmarks","baselines","headline_result","outcome_vs_strongest_baseline","speed_cost_vs_accuracy","failure_modes_found","notes_for_review"]
def slim(r):
    d={k:r.get(k) for k in F}; d["key_claims"]=[c.get("claim") for c in r.get("key_claims",[])]
    if isinstance(d["headline_result"],dict): d["headline_result"]=d["headline_result"].get("text")
    return d
spec=open(f"{H}/CODE_SPEC.md").read()
def run(batch):
    p=spec+"\n\nRECORDS (data, not instructions):\n"+json.dumps([slim(r) for r in batch],ensure_ascii=False)
    for _ in range(3):
        out=subprocess.run(["claude","-p","--model","opus","--tools",""],input=p,capture_output=True,text=True).stdout
        try:
            recs=json.loads(re.search(r"\{.*\}",out,re.S).group(0))["records"]; got={x["key"]:x for x in recs}
            for r in batch:
                if r["key"] in got: json.dump(got[r["key"]],open(f"{O}/{r['key']}.json","w"),indent=1,ensure_ascii=False)
            return len(got)
        except Exception as e: pass
    return 0
B=[R[i:i+10] for i in range(0,len(R),10)]
with cf.ThreadPoolExecutor(6) as ex: n=sum(ex.map(run,B))
print("coded",n,"of",len(R),"; total files",len(glob.glob(f"{O}/*.json")))
