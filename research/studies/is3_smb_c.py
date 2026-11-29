"""SMB c (insilico 11-29): three $200 rules for the main_bn mix, written before running (queue form c), applied AFTER the live SMX rounding (R2, effective minimum) at gross
multipliers m 1.0 and 1.3 (live ~1.2):
 (i)  nohedge: if the rounded alt gross < half the unrounded alt gross, BTC = 0 (the hedge without the thing it hedges is a BTC bet);
 (ii) scaled hedge: BTC target x (rounded alt gross / unrounded alt gross), then the SMX rule on BTC;
 (iii) concentrate: keep the 8 largest |w| alts, scale them to the row's full alt gross (cap max_asset_weight), BTC unchanged, then the SMX rule.
Judge: explore 2023-24 (must beat R2 at $200 at both m), confirm 2025-26 once; vs the $1,000 SR. Seen data (descriptive), no registry.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_smb_c -> research/is3/smb_c.json"""
import json
import numpy as np, pandas as pd
from research.studies import is3_smb_b as B
from kripto import backtest as bt, metrics as mx
from kripto.research import small_band

alts = [x for x in B.c.columns if x != "BTC"]
lim = B.risk["max_asset_weight"]


def rule(wb, name):
    ws = B.rnd(wb, B.eff)
    if name == "R2":
        return ws
    ga_u = wb[alts].abs().sum(axis=1); ga_r = ws[alts].abs().sum(axis=1)
    if name == "nohedge":
        ws = ws.copy(); ws.loc[ga_r < 0.5 * ga_u, "BTC"] = 0.0
        return ws
    if name == "scaled":
        ws = ws.copy(); f = (ga_r / ga_u.replace(0, np.nan)).fillna(0.0)
        btc = (wb["BTC"] * f).rename("BTC").to_frame()
        ws["BTC"] = B.rnd(btc, B.eff[["BTC"]])["BTC"]
        return ws
    if name == "conc8":
        A = wb[alts].abs(); keep = A.rank(axis=1, ascending=False, method="first") <= 8
        wa = wb[alts].where(keep, 0.0)
        k = (ga_u / wa.abs().sum(axis=1).replace(0, np.nan)).fillna(0.0)
        wa = wa.mul(k, axis=0).clip(-lim, lim)
        out = pd.concat([wa, wb[["BTC"]]], axis=1)[wb.columns]
        return B.rnd(out, B.eff)


out = {}
for m in (1.0, 1.3):
    wb = B.risked(B.w0 * B.scale * m)
    for name in ("R2", "nohedge", "scaled", "conc8"):
        rs = bt.run(rule(wb, name), B.c, B.p.get("funding"), B.slip, band=small_band())
        o = {}
        for per, a, b in (("2023-24", "2023-01-01", "2024-12-31"), ("2025-26", "2025-01-01", None)):
            hw = rs.weights.loc[a:b].abs()
            o[per] = {"sr_200": round(mx.sharpe(rs.returns.loc[a:b], 365), 2), "ann%": round(float(rs.returns.loc[a:b].mean() * 365 * 100), 1),
                      "gross": round(float(rs.gross.loc[a:b].mean()), 2), "names": round(float((hw > 1e-9).sum(axis=1).mean()), 1),
                      "btc_share": round(float((hw["BTC"] / hw.sum(axis=1).replace(0, np.nan)).mean()), 2),
                      "corr_1000": None}
        out[f"m{m}_{name}"] = o; print(m, name, o, flush=True)
json.dump(out, open("research/is3/smb_c.json", "w"), indent=1)
