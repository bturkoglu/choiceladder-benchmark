#!/bin/bash
# Amendment A1: environment on lab RTX 5090 (WSL Ubuntu 24.04). Same package versions as stage 0.
set -e
mkdir -p /root/dmexp /mnt/d/dmexp/hf /mnt/d/dmexp/out
cd /root/dmexp
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH=$HOME/.local/bin:$PATH
[ -d venv ] || uv venv -q -p 3.12 venv
. venv/bin/activate
uv pip install -q "torch==2.14.1" --index-url https://download.pytorch.org/whl/cu130
uv pip install -q "transformers==5.24.0" "datasets==5.2.0" peft accelerate sentencepiece huggingface_hub \
   "laya==0.5.3" "bev-decisions==0.2.5" "decider-ai>=1.10.0" "typesafe-sdk==0.7.5" httpx numpy
[ -d kev ] || git clone -q https://github.com/jaredpalmer/kev.git kev
cd kev && git checkout -q 65b1e763943ace53fd3a4aae00d8d08dbd849772 && uv sync --extra serve -q && cd ..
python -c "import torch;print('torch',torch.__version__,torch.cuda.get_device_name(0),torch.cuda.get_device_capability(0))"
echo SETUP_OK
