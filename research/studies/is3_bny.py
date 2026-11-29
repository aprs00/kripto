"""BNY (insilico 11-29): rebuild the stitched walk-forward OOS daily returns of the 9 Binance factor books (latest bnall 1d WF result per strategy) by re-running each fold's
chosen params on today's bnall (research.evaluate, log=False: re-runs of logged configs, descriptive) and taking the fold's 60-d window. Checks fold SR vs stored.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_bny -> data/is3/bny_oos.parquet, research/is3/bny_rebuild.json"""
import glob, json, os
import numpy as np, pandas as pd
from kripto import data, metrics as mx
from kripto.research import evaluate

BOOKS = ["listing_short", "tsmom", "xsmom", "xsmom_k", "blend", "blend_nested", "flow", "carry_trend", "carry"]
p = data.load_panel("bnall", "1d")
series, check = {}, {}
for name in BOOKS:
    f = sorted(glob.glob(f"research/results/*_{name}_bnall_1d.json"))[-1]
    R = json.load(open(f))
    cache, segs, cmp = {}, [], []
    for k, fo in enumerate(R["folds"]):
        key = json.dumps(fo["params"], sort_keys=True)
        if key not in cache:
            res, _ = evaluate(name, p, fo["params"], "bnall", log=False)
            cache[key] = res.returns
        s = pd.Timestamp(fo["from"], tz=cache[key].index.tz)
        seg = cache[key][(cache[key].index >= s) & (cache[key].index < s + pd.Timedelta(days=60))]
        segs.append(seg)
        if fo.get("oos_sharpe") is not None and len(seg) > 10:
            cmp.append((fo["oos_sharpe"], round(mx.sharpe(seg, 365), 2)))
    r = pd.concat(segs); series[name] = r
    a = np.array(cmp)
    check[name] = {"file": os.path.basename(f), "n_folds": len(R["folds"]), "n_param_sets": len(cache), "stored_oos_sr": R["oos"].get("sharpe"),
                   "rebuilt_oos_sr": round(mx.sharpe(r, 365), 2), "fold_sr_corr": round(float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]), 3),
                   "fold_sr_maxabsdiff": round(float(np.abs(a[:, 0] - a[:, 1]).max()), 2), "start": str(r.index[0].date()), "end": str(r.index[-1].date())}
    print(name, check[name], flush=True)
    pd.DataFrame(series).to_parquet("data/is3/bny_oos.parquet")
json.dump(check, open("research/is3/bny_rebuild.json", "w"), indent=1)
