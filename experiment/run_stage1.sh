#!/bin/bash
# usage: run_stage1.sh <out dir> [smoke limit]   (lab RTX 5090, WSL; offline HF cache with pinned revisions, amendment A1)
cd /root/dmexp; mkdir -p "$1"
export PATH=$HOME/.local/bin:$PATH HF_HOME=/mnt/d/dmexp/hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
. venv/bin/activate
DM_OUT="$1" DM_LIMIT="${2:-0}" python stage1_lab.py > "$1/run.log" 2>&1
echo "EXIT $?" >> "$1/run.log"
