"""SMB e (insilico 11-29): dose of the $200 twin (SMX rule with live's effective minimum, R2 of is3_smb_b) to the book's gross multiplier m in {1.0, 1.3, 1.7, 2.0} applied to the
frozen main_bn mix (x main_scale, then apply_risk). Reports deployed share, names, SR 2023-24 / 2025-26 at $200 and $1,000 (the $1,000 SR is scale-free up to the asset cap).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_smb_e -> research/is3/smb_e.json"""
import json
import numpy as np
from research.studies import is3_smb_b as B   # builds the panel, w0, eff, rnd, risked (runs its own table first: ~1 min)
from kripto import backtest as bt, metrics as mx
from kripto.research import default_band, small_band

out = {}
for m in (1.0, 1.3, 1.7, 2.0):
    wb = B.risked(B.w0 * B.scale * m); ws = B.rnd(wb, B.eff)
    rb = bt.run(wb, B.c, B.p.get("funding"), B.slip, band=default_band()); rs = bt.run(ws, B.c, B.p.get("funding"), B.slip, band=small_band())
    o = {}
    for per, a, b in (("2023-24", "2023-01-01", "2024-12-31"), ("2025-26", "2025-01-01", None), ("2026-11", "2026-11-01", None)):
        hw = rs.weights.loc[a:b].abs()
        o[per] = {"sr_1000": round(mx.sharpe(rb.returns.loc[a:b], 365), 2), "sr_200": round(mx.sharpe(rs.returns.loc[a:b], 365), 2) if len(hw) > 60 else None,
                  "deployed": round(float(rs.gross.loc[a:b].mean() / rb.gross.loc[a:b].mean()), 2), "gross_1000": round(float(rb.gross.loc[a:b].mean()), 2),
                  "names_200": round(float((hw > 1e-9).sum(axis=1).mean()), 1), "btc_share_200": round(float((hw["BTC"] / hw.sum(axis=1).replace(0, np.nan)).mean()), 2)}
    out[str(m)] = o; print(m, o, flush=True)
json.dump(out, open("research/is3/smb_e.json", "w"), indent=1)
