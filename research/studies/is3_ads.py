"""ADS (insilico 11-30): persistent skill of HL taker addresses. Records = kripto/flow.py `big` (address, signed net taker $ >= 20k per coin-minute),
collapsed to episodes (address x coin x clock hour, first minute, summed $). Entry = HL minute close of minute m+1 (ffilled), exit +60 / +240 min;
score = side x (coin return - equal-weight HL return over the same window). Explore half 11-12..11-20, test half 11-21..11-29 (CUT).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ads -> research/is3/ads_abc.json"""
import glob, json
import numpy as np, pandas as pd
from scipy import stats as ST

CUT = pd.Timestamp("2026-11-21", tz="UTC")
HS = (60, 240)


def prices():
    fs = sorted(glob.glob("data/hl/flow/*.parquet"))
    D = pd.concat([pd.read_parquet(f, columns=["coin", "minute", "c"]) for f in fs]).drop_duplicates(["coin", "minute"], keep="last")
    P = D.pivot(index="minute", columns="coin", values="c")
    P = P.reindex(np.arange(P.index.min(), P.index.max() + 1)).ffill()
    return P


def episodes(P):
    B = pd.read_parquet("data/is3/ads_big.parquet")
    B["hour"] = B.minute // 60
    E = B.sort_values("minute").groupby(["addr", "coin", "hour"], as_index=False).agg(minute=("minute", "first"), ntl=("ntl", "sum"))
    E = E[E.ntl.abs() >= 20000]
    col = {c: i for i, c in enumerate(P.columns)}
    A = P.to_numpy()
    mk = np.nanmean(A[1:] / A[:-1] - 1, axis=1)               # equal-weight HL minute return
    cm = np.concatenate([[0.0], np.nancumsum(np.log1p(np.nan_to_num(mk)))])
    i0 = (E.minute - P.index[0] + 1).to_numpy()
    ci = E.coin.map(col).to_numpy()
    for h in HS:
        ok = (i0 + h) < len(A)
        r = np.full(len(E), np.nan)
        r[ok] = A[i0[ok] + h, ci[ok]] / A[i0[ok], ci[ok]] - 1
        m = np.full(len(E), np.nan)
        m[ok] = np.expm1(cm[i0[ok] + h] - cm[i0[ok]])
        E[f"er{h}"] = r - m
        E[f"s{h}"] = np.sign(E.ntl) * E[f"er{h}"]
    E["time"] = pd.to_datetime(E.minute * 60, unit="s", utc=True)
    E["day"] = E.time.dt.floor("D")
    E["half"] = np.where(E.time < CUT, 0, 1)
    return E.dropna(subset=[f"s{HS[-1]}"])


def addr_t(E, h, min_n=30, min_days=4):
    d = E.groupby(["addr", "day"])[f"s{h}"].mean().reset_index()
    g = d.groupby("addr")[f"s{h}"]
    n_ev = E.groupby("addr").size()
    out = pd.DataFrame({"mean": g.mean(), "sd": g.std(), "days": g.size()})
    out["n"] = n_ev.reindex(out.index)
    out = out[(out.n >= min_n) & (out.days >= min_days)]
    out["t"] = out["mean"] / (out.sd / np.sqrt(out.days))
    return out


def shuffle(E, seed):
    rng = np.random.default_rng(seed)
    E = E.copy()
    E["addr"] = E.groupby(["coin", "day"]).addr.transform(lambda s: s.to_numpy()[rng.permutation(len(s))])
    return E


def main():
    P = prices()
    E = episodes(P)
    o = {"episodes": len(E), "addrs": int(E.addr.nunique()), "halves": E.half.value_counts().to_dict()}
    for h in HS:
        X0, X1 = E[E.half == 0], E[E.half == 1]
        t0, t1 = addr_t(X0, h), addr_t(X1, h)
        both = t0.index.intersection(t1.index)
        rho = ST.spearmanr(t0.t[both], t1.t[both]).statistic if len(both) > 10 else np.nan
        pl_sd, pl_rho = [], []
        for s in range(100):
            a0, a1 = addr_t(shuffle(X0, s), h), addr_t(shuffle(X1, 1000 + s), h)
            pl_sd.append(a0.t.std())
            bb = a0.index.intersection(a1.index)
            pl_rho.append(ST.spearmanr(a0.t[bb], a1.t[bb]).statistic if len(bb) > 10 else np.nan)
        # persistence of a NON-shuffled split that keeps coin exposure but breaks timing: rho of t between halves for coin-only 'addresses'
        res = {"addr_explore": int(len(t0)), "addr_both": int(len(both)), "t_sd_explore": round(float(t0.t.std()), 3),
               "placebo_t_sd_q50_q95": np.nanpercentile(pl_sd, [50, 95]).round(3).tolist(),
               "share_t_gt2_explore": round(float((t0.t.abs() > 2).mean()), 3),
               "rho_halves": round(float(rho), 3), "placebo_rho_q05_q95": np.nanpercentile(pl_rho, [5, 95]).round(3).tolist()}
        # b: next-half mean of explore-decile addresses (per followed episode, bp), and vs same coin-hour same-side episodes of other addresses
        t0 = t0.assign(dec=pd.qcut(t0.t.rank(method="first"), 10, labels=False))
        X1 = X1.assign(dec=X1.addr.map(t0.dec))
        res["test_by_explore_decile_bp"] = {int(k): [int(len(x)), round(float(x[f"s{h}"].mean() * 1e4), 1)] for k, x in X1.dropna(subset=["dec"]).groupby("dec")}
        res["test_all_bp"] = round(float(X1[f"s{h}"].mean() * 1e4), 1)
        top = X1[X1.dec == 9]
        X1k = X1.assign(key=X1.coin + "|" + (X1.minute // 60).astype(str) + "|" + np.sign(X1.ntl).astype(str))
        oth = X1k[X1k.dec != 9].groupby("key")[f"s{h}"].mean()
        tk = top.assign(key=top.coin + "|" + (top.minute // 60).astype(str) + "|" + np.sign(top.ntl).astype(str))
        tk = tk[tk.key.isin(oth.index)]
        res["top_vs_same_coin_hour_side_bp"] = [int(len(tk)), round(float((tk[f"s{h}"] - tk.key.map(oth)).mean() * 1e4), 1)]
        dd = top.groupby("day")[f"s{h}"].mean()
        res["top_decile_day_t"] = round(float(dd.mean() / (dd.std() / np.sqrt(len(dd)))), 2) if len(dd) > 2 else None
        bot = X1[X1.dec == 0].groupby("day")[f"s{h}"].mean()
        res["bottom_decile_day_t"] = round(float(bot.mean() / (bot.std() / np.sqrt(len(bot)))), 2) if len(bot) > 2 else None
        o[f"h{h}"] = res
        print(h, json.dumps(res), flush=True)
    E.to_parquet("data/is3/ads_episodes.parquet")
    json.dump(o, open("research/is3/ads_abc.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
