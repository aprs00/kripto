"""CSQP d (insilico 2026-11-30): idiosyncratic funding-flip exit. Zero a held short when the coin's day funding <= 0 AND the cross-sectional median
day funding (over coins with a close that day) is > 0; compare with plain and with CSQX's exit (strategies._short_exit_fund), carry@bn and carry_trend@bn
shipped params, bnall 1d, 5 bp fee. Both samples were seen by CSQ: descriptive, not a confirm.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csqp_d -> research/is3/csqp_d.json"""
import json

import numpy as np

from kripto import backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies import is3_sqt as S
from scripts.sr_diff import compare


def main():
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = S.load()
    cost = bt.slippage_model(p["volume"], 1)
    f = p["funding"].reindex(index=c.index, columns=c.columns)
    med = f.where(c.notna()).median(axis=1)
    out = {"median_funding_le0_share": round(float((med <= 0).mean()), 3)}
    for name in ("carry@bn", "carry_trend@bn"):
        prm = cfg[name]["params"]
        fn = REGISTRY[name.split("@")[0]]
        w0 = fn(p, **prm).reindex(index=c.index, columns=c.columns)
        fr = f.reindex_like(w0)
        m_all = (w0 < 0) & (fr <= 0)
        m_idio = m_all & (med > 0).to_numpy()[:, None]
        arms = {"plain": w0, "exit_all": w0.mask(m_all, 0.0), "exit_idio": w0.mask(m_idio, 0.0)}
        rs = {k: bt.run(w, c, p["funding"], cost, band=default_band(), fee=S.FEE).returns for k, w in arms.items()}
        o = {"zeroed_all": int(m_all.sum().sum()), "zeroed_idio": int(m_idio.sum().sum())}
        for k, r in rs.items():
            o[k] = {}
            for s, (lo, hi) in S.SAMPLES.items():
                x = r[(r.index >= lo) & (r.index < hi)]
                w4 = ((1 + x).rolling(4).apply(np.prod, raw=True) - 1)
                o[k][s] = {**S.book_stats(x), "worst4d_date": str(w4.idxmin().date())}
        o["idio_vs_plain"] = compare(rs["exit_idio"][rs["exit_idio"].index < "2026-11-01"], rs["plain"][rs["plain"].index < "2026-11-01"])
        out[name] = o
        print(name, json.dumps(o, default=str)[:2500], flush=True)
    json.dump(out, open("research/is3/csqp_d.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
