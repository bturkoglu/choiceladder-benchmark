"""POST HOC sensitivity checks added after the GPT-6.1 Sol review of draft v0.6 (3 Dec 2026). Writes sens_review.json.
(1) accuracy direction: count 'mixed, less accurate but cheaper' as a loss in accuracy; (2) builders without studies that
also test third-party models (own_model = mixed)."""
import pandas as pd, json, os
H = os.path.dirname(os.path.abspath(__file__)); A = pd.read_csv(f"{H}/studies.csv"); F = A[(A.full == True) & (A.role != "attack")]
c = F[F.outcome.isin(["decision_model_better", "decision_model_worse", "mixed", "tied"])].copy()
c["acc_worse"] = (c.outcome == "decision_model_worse") | ((c.outcome == "mixed") & (c.mixed_type == "accuracy_lower_but_cheaper"))
R = {"accuracy_worse_pct": {r: [round(100 * c[c.role == r].acc_worse.mean(), 1), int((c.role == r).sum())] for r in ["builder", "independent"]}}
b = c[(c.role == "builder") & (c.own == "yes")]
R["builders_own_only"] = dict(n=len(b), better_pct=round(100 * (b.outcome == "decision_model_better").mean(), 1), worse_pct=round(100 * (b.outcome == "decision_model_worse").mean(), 1))
json.dump(R, open(f"{H}/sens_review.json", "w"), indent=1); print(R)
