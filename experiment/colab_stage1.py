"""Stage 1 on Colab Pro (protocol amendment A4). Runs in the background inside the Colab runtime; every step is logged to
Drive, and a rerun resumes where it stopped (finished model x set files are kept on Drive).
Steps: install pinned packages -> download pinned models (prefetch.py) -> rebuild the frozen item sets from the saved
arXiv IDs and STOP unless both files hash to the saved values -> kev server checkout -> stage1_lab.py on all models."""
import hashlib, os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); OUT = "/content/drive/MyDrive/dmexp/stage1"; os.makedirs(OUT, exist_ok=True)
EXPECT = {"sets.json": "ae7b7fdef60386d011ec4fcb010d15eea3ac7de969b2b279fde65d0e1c3f5b1d",
          "calib_sets.json": "fd44ddea2e7de0e9b066326c5545bcfbeb3cc63f7c6a3c94d73e789c8059714f"}
ENV = dict(os.environ, HF_HOME="/content/hf", TOKENIZERS_PARALLELISM="false", HF_HUB_DISABLE_PROGRESS_BARS="1")
LOG = open(f"{OUT}/colab_driver.log", "a")
def log(*a):
    s = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def sh(cmd, env=ENV, check=True):
    log("$", cmd[:160]); r = subprocess.run(cmd, shell=True, env=env, capture_output=True, text=True)
    LOG.write((r.stdout[-3000:] + r.stderr[-3000:]) + "\n"); LOG.flush()
    if check and r.returncode: log("FAILED rc", r.returncode, r.stderr[-800:]); sys.exit(1)
    return r
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

log("driver start;", sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", check=False).stdout.strip())
sh('pip install -q "transformers==5.24.0" "datasets==5.2.0" peft accelerate sentencepiece huggingface_hub certifi '
   '"laya==0.5.3" "bev-decisions==0.2.5" "decider-ai>=1.10.0" "typesafe-sdk==0.7.5" httpx uv')
sh("python -c 'import torch;print(torch.__version__, torch.cuda.get_device_name(0))'")
if not os.path.exists("/content/hf/PREFETCH_DONE"):
    sh(f"cd {H} && python prefetch.py"); open("/content/hf/PREFETCH_DONE", "w").write("ok")
if not os.path.exists(f"{OUT}/sets.json"):
    tmp = "/content/sets_rebuild"; sh(f"rm -rf {tmp}")
    sh(f"cd {H} && ARXIV_IDS={H}/arxivfresh_ids.txt ARXIV_SKIPPED={H}/arxiv_skipped.json python make_sets.py {tmp}")
    got = {f: sha(f"{tmp}/{f}") for f in EXPECT}
    if got != EXPECT: log("STOP: rebuilt item sets differ from the frozen ones", got); sys.exit(2)
    sh(f"cp {tmp}/sets.json {tmp}/calib_sets.json {tmp}/sets_meta.json {OUT}/")
else:
    got = {f: sha(f"{OUT}/{f}") for f in EXPECT}
    if got != EXPECT: log("STOP: item sets on Drive differ from the frozen ones", got); sys.exit(2)
log("item sets verified (sha256 identical to the frozen files)")
if not os.path.exists("/root/dmexp/kev/.venv"):
    sh("mkdir -p /root/dmexp && cd /root/dmexp && (test -d kev || git clone -q https://github.com/jaredpalmer/kev.git kev) && cd kev && "
       "git checkout -q 65b1e763943ace53fd3a4aae00d8d08dbd849772 && uv sync --extra serve -q")
log("starting stage1_lab.py")
r = subprocess.run(f"cd {H} && python stage1_lab.py", shell=True, env=dict(ENV, DM_OUT=OUT, HF_HUB_OFFLINE="1"),
                   stdout=open(f"{OUT}/run.log", "a"), stderr=subprocess.STDOUT)
log("stage1_lab.py exit", r.returncode)
