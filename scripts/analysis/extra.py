"""Extra numbers requested in review 1: dates, conditional failure rates, access-stratified role gap, residual counts."""
import json, os, ast, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); D = pd.read_csv(f"{H}/studies.csv")
for c in ["fails", "use", "bench"]: D[c] = D[c].apply(ast.literal_eval)
X = {}
d = D.date.where(D.date.str.match(r"2026-\d\d-\d\d"))
X["dated"] = int(d.notna().sum()); X["before_14sep"] = int((d < "2026-09-14").sum()); X["undated_or_month_only"] = int(d.isna().sum())
F = D[D.full]
def cond(fail, col):
    t = F[F[col]]; return dict(tested=len(t), found=int(t.fails.apply(lambda l: fail in l).sum()), found_untested=int(F[~F[col]].fails.apply(lambda l: fail in l).sum()))
X["miscal_given_calib"] = cond("miscalibration_overconfidence", "calib"); X["order_given_ordertest"] = cond("option_order_or_wording", "order_test")
G = F[(F.role != "attack") & ~F.outcome.isin(["no_comparison", "unclear"])]
X["role_x_access"] = {f"{a}|{r}": dict(n=len(g), better=round(100 * g.win.mean(), 1) if len(g) else None, worse=round(100 * g.lose.mean(), 1) if len(g) else None)
                      for a in ["open_weights", "closed_api", "both"] for r in ["builder", "independent"] for g in [G[(G.access == a) & (G.role == r)]]}
X["logprob_baseline"] = dict(n=int((G.base == "llm_logprob_readout").sum()), better=round(100 * G[G.base == "llm_logprob_readout"].win.mean(), 1), worse=round(100 * G[G.base == "llm_logprob_readout"].lose.mean(), 1))
X["role_counts_all"] = D.role.value_counts().to_dict(); X["own_mixed"] = int((D.own == "mixed").sum())
X["full_no_comparison"] = int(F.outcome.isin(["no_comparison", "unclear"]).sum()); X["full_attack"] = int((F.role == "attack").sum())
X["speed_other_examples"] = F[F.speed == "other"].outcome.value_counts().to_dict()
import glob as _g
L_ = os.path.join(H, "..", "lit"); run = {"all": [0, 0], "builder": [0, 0], "independent": [0, 0]}
for _, r in F.iterrows():
    e = json.load(open(f"{L_}/extract/{r.key}.json")); y = e.get("baselines", {}).get("llm_logprob_readout") == "yes"
    for g in ["all", r.role]:
        if g in run: run[g][0] += int(y); run[g][1] += 1
X["logprob_baseline_run"] = {g: dict(n=v[0], of=v[1], pct=round(100 * v[0] / v[1])) for g, v in run.items()}
json.dump(X, open(f"{H}/extra.json", "w"), indent=1); print(json.dumps(X, indent=1))
