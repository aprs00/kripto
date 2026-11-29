"""BNY a (insilico 11-29): pooled test of the 9 Binance factor books' stitched WF OOS daily returns (data/is3/bny_oos.parquet from is3_bny.py): SR 2023-24 vs 2025-26 per book
and for the equal-risk mix (each book / its full-sample sd), 20-d block bootstrap within each period (rows resampled jointly = cross-book correlation kept), 5000 draws:
CI of SR(23-24) - SR(25-26) and p = share of draws <= 0. Effective number of books = (sum eig)^2 / sum eig^2 of the daily correlation matrix (2023-26).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_bny_a -> research/is3/bny_a.json"""
import json
import numpy as np, pandas as pd

D = pd.read_parquet("data/is3/bny_oos.parquet").loc["2023-01-01":].dropna()
D = D / D.std()
D["MIX"] = D.mean(axis=1)
A, B = D.loc[:"2024-12-31"], D.loc["2025-01-01":]
sr = lambda x: x.mean(axis=0) / x.std(axis=0) * np.sqrt(365)
rng = np.random.default_rng(29)


def boot(X, n=5000, L=20):
    T = len(X); k = int(np.ceil(T / L)); V = X.to_numpy(); out = np.empty((n, V.shape[1]))
    for i in range(n):
        idx = (rng.integers(0, T - L + 1, k)[:, None] + np.arange(L)).ravel()[:T]
        s = V[idx]; out[i] = s.mean(0) / s.std(0) * np.sqrt(365)
    return out


ba, bb = boot(A), boot(B)
diff = ba - bb
C = D.drop(columns="MIX").corr(); ev = np.linalg.eigvalsh(C.to_numpy())
out = {"window_A": [str(A.index[0].date()), str(A.index[-1].date())], "window_B": [str(B.index[0].date()), str(B.index[-1].date())],
       "n_eff_books": round(float(ev.sum() ** 2 / (ev ** 2).sum()), 2), "mean_pair_corr": round(float(C.to_numpy()[np.triu_indices(len(C), 1)].mean()), 2),
       "books": {}}
for j, col in enumerate(D.columns):
    out["books"][col] = {"sr_23_24": round(float(sr(A[col])), 2), "sr_25_26": round(float(sr(B[col])), 2), "diff": round(float(sr(A[col]) - sr(B[col])), 2),
                         "ci90": [round(float(np.percentile(diff[:, j], 5)), 2), round(float(np.percentile(diff[:, j], 95)), 2)],
                         "p_drop_le_0": round(float((diff[:, j] <= 0).mean()), 3),
                         "sr_25_26_ci90": [round(float(np.percentile(bb[:, j], 5)), 2), round(float(np.percentile(bb[:, j], 95)), 2)]}
    print(col, out["books"][col])
out["corr"] = C.round(2).to_dict()
print("n_eff", out["n_eff_books"], "mean corr", out["mean_pair_corr"])
json.dump(out, open("research/is3/bny_a.json", "w"), indent=1)
