# Stage 0 result (Colab, Tesla T4 fallback; 2026-11-24 13:14-13:21 UTC). Train items only; no test predictions.

Packages: laya 0.5.3, bev 0.2.5, decider (version n/a), typesafe_sdk 0.7.5, transformers 5.24.0, torch 2.14.1+cu130, datasets 5.2.0 -> all OK.

Data: banking77 train 10003 / test 3080; sst5 8544/1101/2210; boolq 9427/3270; agnews 120000/7600; wildframe 1000 (single split);
brighter_en train 2764 / dev 230 / test 5528. FAIL intentgrasp: config required ('all' or 'gem') -> use config 'gem'.

Models (one BANKING77 train item, 10 options; first call includes loading):
- Laya OK (model 'laya-rl-agent'): returns choice + per-option probabilities.
- Beveridge OK: choice, confidence, per-option probabilities (0.19 s).
- Decider-2B OK: list of {choice, confidence, probs{option: p}} (first call 112 s incl. load/compile; T4 has no bf16 compile).
- Kev-0.8B OK via kev.serve + typesafe_sdk (0.31 s): ChoiceAnswer objects; usage reports output_tokens=171 (check what this counts).
- Qwen3.5-0.8B-Base label-string scoring OK: per-option softmax probabilities.

Fixes for stage 1: IntentGrasp config 'gem'; WildFrame has one split (use it as test, no train); latency only after warm-up and on
one fixed GPU (A100/L4, not T4); check Kev usage.output_tokens meaning; record laya model id per call.
