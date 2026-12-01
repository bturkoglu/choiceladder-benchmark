"""Amendment A1.2: download every pinned model/dataset at its SHA and make the local cache resolve the repo to that SHA."""
import os, sys
from huggingface_hub import snapshot_download, constants
H = os.path.dirname(os.path.abspath(__file__))
for line in open(f"{H}/pins.txt"):
    p = line.split()
    if len(p) != 2 or p[0].startswith('github'): continue
    kind, repo = p[0].split('/', 1); sha = p[1]; rt = 'model' if kind == 'models' else 'dataset'
    path = snapshot_download(repo, revision=sha, repo_type=rt)
    d = os.path.join(constants.HF_HUB_CACHE, f"{kind}--{repo.replace('/', '--')}", 'refs'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'main'), 'w').write(sha)
    print('OK', rt, repo, sha[:10], path, flush=True)
