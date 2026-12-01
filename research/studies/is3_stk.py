"""InSilico pass 3, STK (12-01): the three shipped main books stacked in two venue accounts. Descriptive, NOT registered (no signal chosen).

HL account ($500): HL main (blend_nested, live params, x main_scale) on its own equity + the pair book's HL legs at the pair's $1,000 notional.
BN account ($500): main_bn (flow .5 + blend_nested@bn .5, x main_scale) + ladder sleeve (2.9 %/order, 5 slots, one-bar-late fills) + the pair's BN legs.
Total return = .5 R_hlacct + .5 R_bnacct. $200 version: $100 per account, minimum orders rounded by the SMX rule.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_stk     # -> research/is3/stk.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band, round_to_min, small_minima
from kripto.strategies import REGISTRY, _ffill_targets
from research.studies import is3_e2risk as RK

cfg = json.load(open("config/strategies.json"))
risk = json.load(open("config/risk.json"))
MS = risk["main_scale"]
LAD = 0.029
SAMPLES = {"explore": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}


def weights(p, ents):
    cols = p["close"].columns
    return sum(a * _ffill_targets(REGISTRY[cfg[n].get("strategy", n.split("@")[0])](p, **cfg[n].get("params", {}))).reindex(columns=cols).fillna(0.0)
               for n, a in ents.items())


def run(p, w, fee, band, mins=None, eq=None):
    if mins is not None:
        w = round_to_min(w, mins / eq)
    r = bt.run(w, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=band, fee=fee)
    return r.returns, r.gross


def ladder(size, drop=()):
    k = RK.kept(RK.fills())
    if drop:
        k = k[~k.coin.isin(drop)]
    return RK.booked(k, size=size)


def legs():
    """Daily returns + gross per leg; big = live sizes, small = the $200 stack ($100 per account)."""
    L = {}
    p = data.load_panel("hl", "1d")
    w = weights(p, {"blend_nested": 1.0}) * MS["main"]
    L["main"] = run(p, w, 0.00045, default_band())
    L["main_s"] = run(p, w, 0.00045, 10 / 100, pd.Series(10.0, p["close"].columns), 100)
    del p
    p = data.load_panel("bnall", "1d")
    w = weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * MS["main_bn"]
    mins = small_minima(p["close"].columns, "bnall")
    L["main_bn"] = run(p, w, 0.0005, default_band())
    L["main_bn_s"] = run(p, w, 0.0005, float(mins.min()) / 100, mins, 100)
    del p
    p = data.load_panel("pair", "1d")
    w = weights(p, {"fspread_hold@pair": .5})
    hl = [c for c in w.columns if c.endswith("@hl")]
    bn = [c for c in w.columns if c.endswith("@bn")]
    for v, cs, fee in (("hl", hl, 0.00045), ("bn", bn, 0.0005)):
        wv = w.copy()
        wv[[c for c in w.columns if c not in cs]] = 0.0
        L[f"pair_{v}"] = run(p, wv, fee, default_band())
        # $200 stack: legs both at the larger minimum ($10) relative to $200 total; returns re-based on $200 total
        L[f"pair_{v}_s"] = run(p, wv, fee, 10 / 200, pd.Series(10.0, w.columns), 200)
    del p
    lad = ladder(LAD)
    lad_s = ladder(0.05, drop=("BTC", "ETH"))  # $100 account: 2.9 % = $2.9 >= half of $5 -> $5; BTC $50 / ETH $20 minimums -> dropped
    R = pd.DataFrame({k: v[0] for k, v in L.items()})
    G = pd.DataFrame({k: v[1] for k, v in L.items()})
    R.index = pd.to_datetime(R.index, utc=True).floor("D")
    G.index = R.index
    R["lad"], R["lad_s"] = lad.reindex(R.index), lad_s.reindex(R.index)
    return R, G


def st(r):
    e = (1 + r).cumprod()
    return {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1), "vol": round(float(r.std() * np.sqrt(365)), 3),
            "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1), "worst1d%": round(float(r.min() * 100), 1),
            "worst7d%": round(float(((1 + r).rolling(7).apply(np.prod, raw=True) - 1).min() * 100), 1)}


def accounts(R, sfx=""):
    hl = R["main" + sfx] + 2 * R["pair_hl" + sfx]
    bn = R["main_bn" + sfx] + R["lad" + sfx] + 2 * R["pair_bn" + sfx]
    return hl, bn


def path(rA, rB, ratio=0.70, guard=0.40):
    """Two accounts from 1.0 each; transfer to 50/50 when one < ratio x the other; count guard hits (account 40 % below its peak since the last transfer)."""
    A = B = 1.0
    pa = pb = 1.0
    ntr = ng = 0
    tot, worst_acct = [], 0.0
    for a, b in zip(rA, rB):
        A *= 1 + a; B *= 1 + b
        pa, pb = max(pa, A), max(pb, B)
        worst_acct = min(worst_acct, A / pa - 1, B / pb - 1)
        if A < (1 - guard) * pa or B < (1 - guard) * pb:
            ng += 1
        if min(A, B) < ratio * max(A, B):
            A = B = (A + B) / 2; pa, pb = A, B; ntr += 1
        tot.append(A + B)
    return np.array(tot) / 2, ntr, ng, worst_acct


def p_ruin(rA, rB, horizon=730, n=3000, block=30, seed=7, transfers=True):
    x = np.column_stack([rA, rB]); rng = np.random.default_rng(seed); nb = int(np.ceil(horizon / block))
    hit_acct = hit_tot = 0; ntr = []
    for _ in range(n):
        s = rng.integers(0, len(x) - block, nb)
        p = np.concatenate([x[i:i + block] for i in s])[:horizon]
        if transfers:
            tot, k, _, w = path(p[:, 0], p[:, 1])
        else:
            ea, eb = np.cumprod(1 + p[:, 0]), np.cumprod(1 + p[:, 1])
            w = min((ea / np.maximum.accumulate(np.maximum(ea, 1)) - 1).min(), (eb / np.maximum.accumulate(np.maximum(eb, 1)) - 1).min())
            tot, k = (ea + eb) / 2, 0
        ntr.append(k)
        hit_acct += w <= -0.5
        hit_tot += (tot / np.maximum.accumulate(np.maximum(tot, 1)) - 1).min() <= -0.5
    return {"P_account_-50%": round(hit_acct / n, 4), "P_total_-50%": round(hit_tot / n, 4), "transfers_per_2y_median": float(np.median(ntr))}


def main():
    R, G = legs()
    R = R.loc["2023-07-01":"2026-10-31"]
    G = G.reindex(R.index)
    R = R.dropna(subset=["main", "main_bn", "pair_hl", "pair_bn"]).fillna({"lad": 0.0, "lad_s": 0.0})
    G = G.reindex(R.index)
    out = {"days": int(len(R)), "from": str(R.index[0].date()), "to": str(R.index[-1].date()), "main_scale": MS}
    hl, bn = accounts(R)
    hls, bns = accounts(R, "_s")
    homes = {"HL main": R["main"], "main_bn(+ladder)": R["main_bn"] + R["lad"], "main@pair": R["pair_hl"] + R["pair_bn"]}
    homes_s = {"HL main": R["main_s"], "main_bn(+ladder)": R["main_bn_s"] + R["lad_s"], "main@pair": R["pair_hl_s"] + R["pair_bn_s"]}
    series = {**homes, "three_accounts_1/3": pd.concat(homes, axis=1).mean(axis=1), "STACK": .5 * hl + .5 * bn, "STACK_hl_acct": hl, "STACK_bn_acct": bn}
    series_s = {**homes_s, "STACK": .5 * hls + .5 * bns, "STACK_hl_acct": hls, "STACK_bn_acct": bns}
    for nm, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **SAMPLES}.items():
        out[f"usd1000_{nm}"] = {k: st(v.loc[lo:hi]) for k, v in series.items()}
        out[f"usd200_{nm}"] = {k: st(v.loc[lo:hi]) for k, v in series_s.items()}
    out["by_year_SR"] = {k: {int(y): round(float(g.mean() / g.std() * np.sqrt(365)), 2) for y, g in v.groupby(v.index.year)} for k, v in series.items() if k in ("STACK", "HL main", "main_bn(+ladder)", "three_accounts_1/3")}
    # costs: fees+slippage are inside each leg's returns; gross per account (x its own $500 equity)
    gh = G["main"] + 2 * G["pair_hl"]; gb = G["main_bn"] + 2 * G["pair_bn"]
    out["gross_x_equity"] = {"hl_acct": {"median": round(float(gh.median()), 2), "p95": round(float(gh.quantile(.95)), 2), "max": round(float(gh.max()), 2)},
                             "bn_acct_ex_ladder": {"median": round(float(gb.median()), 2), "p95": round(float(gb.quantile(.95)), 2), "max": round(float(gb.max()), 2)},
                             "ladder_max_open": "5 slots x 2.9 % = .145", "pair_leg_gross_median": {v: round(float(G[f'pair_{v}'].median()), 3) for v in ("hl", "bn")}}
    dep = {}
    for k, kb in (("main_s", "main"), ("main_bn_s", "main_bn"), ("pair_hl_s", "pair_hl"), ("pair_bn_s", "pair_bn")):
        dep[kb] = round(float((G[k] / G[kb].replace(0, np.nan)).loc["2025":].median()), 2)
    # small gross is relative to $100 for main/main_bn and to $200 for pair legs; big likewise relative to its own base -> share is like for like
    big_usd = G["main"] * 500 + G["main_bn"] * 500 + (G["pair_hl"] + G["pair_bn"]) * 1000
    sm_usd = G["main_s"] * 100 + G["main_bn_s"] * 100 + (G["pair_hl_s"] + G["pair_bn_s"]) * 200
    dep["stack_total_usd_share_2025_26"] = round(float((sm_usd / (big_usd * 0.2)).loc["2025":].median()), 2)
    out["deployed_200"] = dep
    tot, ntr, ng, wa = path(hl.to_numpy(), bn.to_numpy())
    out["history_transfers"] = {"n_transfers": ntr, "guard_hits_days": ng, "worst_account_dd_since_transfer%": round(wa * 100, 1)}
    out["corr_accounts"] = round(float(hl.corr(bn)), 2)
    out["corr_legs"] = R[["main", "main_bn", "lad", "pair_hl", "pair_bn"]].corr().round(2).to_dict()
    out["ruin_2y"] = {"with_transfers": p_ruin(hl.to_numpy(), bn.to_numpy()), "no_transfers": p_ruin(hl.to_numpy(), bn.to_numpy(), transfers=False),
                      "confirm_only_with_transfers": p_ruin(hl.loc["2025":].to_numpy(), bn.loc["2025":].to_numpy())}
    worst7 = {k: out["usd1000_all"][k]["worst7d%"] for k in ("STACK_hl_acct", "STACK_bn_acct")}
    b_pass = all(v > -25 for v in worst7.values()) and out["ruin_2y"]["with_transfers"]["P_account_-50%"] <= 0.05
    best = max(homes, key=lambda k: out["usd1000_confirm"][k]["SR"])
    c_pass = out["usd1000_confirm"]["STACK"]["SR"] > out["usd1000_confirm"][best]["SR"] and b_pass and dep["stack_total_usd_share_2025_26"] >= 0.5
    out["verdict"] = {"b_pass": bool(b_pass), "worst7d_accounts": worst7, "best_home_confirm": best, "c_pass": bool(c_pass)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/stk.json", "w"), indent=1)


if __name__ == "__main__":
    main()
