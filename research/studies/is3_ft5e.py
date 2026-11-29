"""FT5E (insilico 11-29): FORWARD ledger of the frozen T5e rule (prereg T5e_upspike_z8_b2_h60, 2026-11-24) on HL's own 1-min bars (data/hl/flow, since 2026-11-12, unseen by every T5 test).
Rule, unchanged: event = minute q with log r >= 8 x sigma (sigma = sd of 1-min log returns over the previous 24 h, shift 1) and breadth >= 2 (coins of the universe with a >= 3 sigma up
minute in the same minute, the spiking coin included); one event per coin per 15 min; long from the close of q+1 to the close of q+61. Base = 3 same-coin up minutes of 3-5 sigma (same
15-min thinning), via is3_lib.matched. Universe (fixed 11-29 before any score): coins with trades in >= 80 % of the panel's minutes. Costs: 13 bp round trip (the T5e reference) and HL
2 x 4.5 bp fee + live median slippage. Not registered. Weekly in the retro, next to is3_e1h.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ft5e -> research/is3/ft5e_c.json"""
import json, sys
import numpy as np, pandas as pd
from research.studies import is3_lib as L

ZMIN, BREADTH, HOLD, THIN, Z3, Z5 = 8.0, 2, 60, 15, 3.0, 5.0


def thin(hits: np.ndarray, gap: int) -> np.ndarray:
    """Per column, keep a hit only if the previous KEPT hit is >= gap rows earlier."""
    out = np.zeros_like(hits)
    for j in range(hits.shape[1]):
        last = -10 ** 9
        for i in np.flatnonzero(hits[:, j]):
            if i - last >= gap:
                out[i, j] = True; last = i
    return out


def events(P: dict, coins=None):
    c = P["close"] if coins is None else P["close"][coins]
    lr = np.log(c).diff()
    sig = lr.rolling(1440, min_periods=720).std().shift(1)
    z = (lr / sig).to_numpy()
    up3 = np.nan_to_num(z) >= Z3
    br = up3.sum(axis=1)
    spike = (np.nan_to_num(z) >= ZMIN) & (br[:, None] >= BREADTH)
    mid = (np.nan_to_num(z) >= Z3) & (np.nan_to_num(z) < Z5)
    C = c.to_numpy(); T = len(C)

    def rows(mask):
        m = thin(mask, THIN); out = []
        for i, j in zip(*np.nonzero(m)):
            if i + 1 + HOLD < T and np.isfinite(C[i + 1, j]) and np.isfinite(C[i + 1 + HOLD, j]):
                out.append({"time": c.index[i], "coin": c.columns[j], "side": 1, "gross": C[i + 1 + HOLD, j] / C[i + 1, j] - 1, "z": z[i, j], "breadth": int(br[i]), "m": 0})
        return pd.DataFrame(out, columns=["time", "coin", "side", "gross", "z", "breadth", "m"])
    return rows(spike), rows(mid)


def selftest():
    idx = pd.date_range("2026-01-01", periods=3000, freq="1min", tz="UTC")
    rng = np.random.default_rng(1)
    base = np.exp(np.cumsum(rng.normal(0, 1e-4, (3000, 3)), axis=0)) * 100
    base[2000:, 0] *= 1.01                   # coin A: +1 % jump at minute 2000 (~100 sigma)
    base[2000:, 1] *= 1.0006                 # coin B: +6 bp (~6 sigma >= 3: breadth partner)
    base[2061:, 0] *= 1.02                   # A: +2 % between entry (2001) and exit (2061)? exit close at 2061 includes it
    P = {"close": pd.DataFrame(base, idx, ["A", "B", "C"])}
    e, _ = events(P)
    assert len(e) == 1 and e.coin.iloc[0] == "A" and e.time.iloc[0] == idx[2000] and e.breadth.iloc[0] == 2, e
    exp = base[2061, 0] / base[2001, 0] - 1
    assert abs(e.gross.iloc[0] - exp) < 1e-12
    P2 = {"close": P["close"].copy()}; P2["close"].iloc[2000:, 1] /= 1.0006     # remove the partner -> breadth 1 -> no event
    assert len(events(P2)[0]) == 0
    print("selftest ok: one planted spike with one partner -> exactly one event, entry q+1, exit q+61; no partner -> none")


if __name__ == "__main__":
    selftest()
    if sys.argv[1:] == ["selftest"]:
        raise SystemExit
    from research.studies.is3_e1h import hl_minute_panel
    P = hl_minute_panel()
    share = (P["volume"] > 0).mean()
    coins = sorted(share[share >= 0.80].index)
    Pu = {k: v[coins] for k, v in P.items()}
    fn = lambda p: events(p)[0]
    nul = L.null_check(fn, Pu, n=10)
    caus = L.check_causal(fn, Pu, str(Pu["close"].index[-1] - pd.Timedelta(days=4)))
    e, pool = events(P, coins)
    base = L.matched(e, pool, k=3) if len(e) else pool.iloc[:0]
    s = L.stats(e, base) if len(e) >= 3 else {"n": int(len(e))}
    gross = float(e.gross.mean() * 1e4) if len(e) else None
    out = {"from": str(P["close"].index[0]), "to": str(P["close"].index[-1]), "universe": len(coins), "coins": coins, "events": int(len(e)), "pool": int(len(pool)), "null_check": nul, "causal_ok": caus,
           "stats": s, "net_bp_13": round(gross - 13, 1) if gross is not None else None, "net_bp_hl_fee_slip": round(gross - 2 * (4.5 + 0.6), 1) if gross is not None else None,
           "events_list": e.assign(time=e.time.astype(str), gross_bp=(e.gross * 1e4).round(1)).drop(columns=["gross", "m"]).to_dict("records")}
    print(json.dumps({k: v for k, v in out.items() if k not in ("coins", "events_list")}, default=str))
    json.dump(out, open("research/is3/ft5e_c.json", "w"), indent=1, default=str)
