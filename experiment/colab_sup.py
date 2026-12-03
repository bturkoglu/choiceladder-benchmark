"""Supervised ModernBERT-large reference (protocol amendment A5, fixed 2026-12-03 before training). Runs inside Colab;
writes <OUT>/mbert_s<seed>__<set>.jsonl (rows like stage 1: id, gold, pred, probs, sec, kind='main') and a log.
Resumes: finished (seed, set) files are kept. Reads the frozen test items from Drive and stops if their hash differs."""
import collections, hashlib, json, math, os, random, sys, time
import numpy as np, torch
from huggingface_hub import snapshot_download
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup

SETS_PATH = "/content/drive/MyDrive/dmexp/stage1/sets.json"; OUT = "/content/drive/MyDrive/dmexp/sup"; os.makedirs(OUT, exist_ok=True)
SETS_SHA = "ae7b7fdef60386d011ec4fcb010d15eea3ac7de969b2b279fde65d0e1c3f5b1d"
MODEL, MREV = "answerdotai/ModernBERT-large", "45bb4654a4d5aaff24dd11d4781fa46d39bf8c13"
PIN = {"PolyAI/banking77": "1846984189f2bc0ac51c6fc3a600fa9e1714e0c6", "SetFit/sst5": "e51bdcd8cd3a30da231967c1a249ba59361279a3",
       "google/boolq": "35b264d03638db9f4ce671b711558bf7ff0f80d5", "fancyzhx/ag_news": "eb185aade064a813bc0b7f42de02595523103ca4"}
SEED0 = 20261124; LOG = open(f"{OUT}/log.txt", "a")
def log(*a):
    s = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def ld(repo, *a, **k): return load_dataset(snapshot_download(repo, revision=PIN[repo], repo_type="dataset"), *a, **k)

if hashlib.sha256(open(SETS_PATH, "rb").read()).hexdigest() != SETS_SHA: log("STOP: sets.json hash differs"); sys.exit(2)
TEST = json.load(open(SETS_PATH)); log("start; GPU", torch.cuda.get_device_name(0), "; sets.json verified")

def train_items(name):
    if name == "banking77":
        d = ld("PolyAI/banking77")["train"]; names = [n.replace("_", " ") for n in d.features["label"].names]
        return [(r["text"], None, names[r["label"]]) for r in d]
    if name == "sst5":
        L5 = ["very negative", "negative", "neutral", "positive", "very positive"]
        return [(r["text"], None, L5[r["label"]]) for r in ld("SetFit/sst5")["train"]]
    if name == "boolq":
        return [(r["passage"], r["question"].rstrip("?") + "?", "yes" if r["answer"] else "no") for r in ld("google/boolq")["train"]]
    if name == "agnews":
        LA = ["world", "sports", "business", "science and technology"]; d = ld("fancyzhx/ag_news")["train"]
        by = collections.defaultdict(list)
        for r in d: by[LA[r["label"]]].append((r["text"], None, LA[r["label"]]))
        rng = random.Random(SEED0); keys = sorted(by); [rng.shuffle(by[k]) for k in keys]; out = []; i = 0
        while len(out) < 20000:
            k = keys[i % len(keys)]
            if by[k]: out.append(by[k].pop())
            i += 1
        rng.shuffle(out); return out

def enc(tok, items, maxlen):
    a = [q if q else t for t, q, _ in items]; b = [t if q else None for t, q, _ in items]
    if any(x is not None for x in b): return tok(a, b, truncation="only_second", max_length=maxlen, padding=True, return_tensors="pt")
    return tok(a, truncation=True, max_length=maxlen, padding=True, return_tensors="pt")

tok = AutoTokenizer.from_pretrained(MODEL, revision=MREV)
for name in ["banking77", "sst5", "agnews", "boolq"]:
    test = TEST[name]; options = test[0]["options"]; lab = {o: i for i, o in enumerate(options)}
    maxlen, bs = (512, 16) if name == "boolq" else (128, 32)
    tr = None
    for seed in [1, 2, 3]:
        path = f"{OUT}/mbert_s{seed}__{name}.jsonl"
        if os.path.exists(path): log("skip", path); continue
        if tr is None: tr = train_items(name); log(name, "train items", len(tr), "labels", len(options))
        assert all(g in lab for _, _, g in tr)
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL, revision=MREV, num_labels=len(options)).cuda()
        steps = math.ceil(len(tr) / bs) * 3
        nd = ["bias", "norm"]; params = [{"params": [p for n, p in model.named_parameters() if not any(x in n.lower() for x in nd)], "weight_decay": 0.01},
                                         {"params": [p for n, p in model.named_parameters() if any(x in n.lower() for x in nd)], "weight_decay": 0.0}]
        opt = torch.optim.AdamW(params, lr=2e-5); sch = get_linear_schedule_with_warmup(opt, int(0.06 * steps), steps)
        g = random.Random(seed); t0 = time.time(); model.train(); step = 0
        for ep in range(3):
            order = list(range(len(tr))); g.shuffle(order)
            for i in range(0, len(order), bs):
                batch = [tr[j] for j in order[i:i + bs]]; x = {k: v.cuda() for k, v in enc(tok, batch, maxlen).items()}
                y = torch.tensor([lab[c] for _, _, c in batch]).cuda()
                with torch.autocast("cuda", dtype=torch.bfloat16): loss = model(**x, labels=y).loss
                loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sch.step(); opt.zero_grad(); step += 1
                if step % 200 == 0: log(name, "seed", seed, "step", step, "/", steps, "loss", round(float(loss), 4), f"{time.time() - t0:.0f}s")
        model.eval(); rows = []
        with torch.no_grad():
            for it in test[:20]:   # warm-up
                with torch.autocast("cuda", dtype=torch.bfloat16): model(**{k: v.cuda() for k, v in enc(tok, [(it["text"], it["question"] if name == "boolq" else None, it["gold"])], maxlen).items()})
            for it in test:
                x = {k: v.cuda() for k, v in enc(tok, [(it["text"], it["question"] if name == "boolq" else None, it["gold"])], maxlen).items()}
                torch.cuda.synchronize(); t = time.time()
                with torch.autocast("cuda", dtype=torch.bfloat16): lo = model(**x).logits.float()
                torch.cuda.synchronize(); dt = time.time() - t
                p = torch.softmax(lo[0], -1).cpu().numpy(); probs = {o: round(float(p[i]), 6) for i, o in enumerate(options)}
                rows.append(dict(id=it["id"], gold=it["gold"], pred=max(probs, key=probs.get), probs=probs, sec=dt, kind="main"))
        acc = np.mean([r["pred"] == r["gold"] for r in rows])
        with open(path + ".tmp", "w") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
        os.replace(path + ".tmp", path); log("DONE", name, "seed", seed, "acc", round(float(acc), 4), "train", f"{time.time() - t0:.0f}s")
        del model, opt; torch.cuda.empty_cache()
log("ALL DONE")
