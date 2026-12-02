"""HLL2 (research 2026-12-02, focus track F1): does HL's thinner book wick BELOW Binance's price, and does a resting HL bid priced off
Binance's last close earn the snap-back? Descriptive, not registered. Pre-registration: research/studies/hll2_prereg.json (written and
committed before the first run; nothing in it may change after).

Data: HL minute bars from our websocket trades (data/hl/flow, since 2026-11-12, non-backfillable) and Binance USDT-M 1-min klines from the
public daily archive data.binance.vision (cache data/is3/hll2/, gitignored data dir).

    PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.hll2 [--download] [--confirm]
"""
import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FLOW = ROOT / "data" / "hl" / "flow"
CACHE = ROOT / "data" / "is3" / "hll2"
PRE = json.loads((ROOT / "research" / "studies" / "hll2_prereg.json").read_text())
OUT = ROOT / "research" / "studies" / "hll2.json"
URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip"
FEE_IN, FEE_OUT, SLIP = 1.5e-4, 4.5e-4, 5e-4
THROUGH = PRE["through_bp"] * 1e-4
GAP = 30
EXP_END = pd.Timestamp(PRE["explore_end"], tz="UTC")
CONF_END = pd.Timestamp(PRE["confirm_end"], tz="UTC")


def bn_sym(c: str) -> str:
    return ("1000" + c[1:] if c.startswith("k") else c) + "USDT"


def hl_flow() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(f, columns=["coin", "minute", "l", "c"]) for f in sorted(FLOW.glob("*.parquet"))])
    return d.drop_duplicates(["coin", "minute"], keep="last")


def download(coins, days):
    CACHE.mkdir(parents=True, exist_ok=True)
    for c in coins:
        s = bn_sym(c)
        for d in days:
            f = CACHE / f"{s}-{d}.parquet"
            miss = CACHE / f"{s}-{d}.missing"
            if f.exists() or miss.exists():
                continue
            try:
                b = urllib.request.urlopen(URL.format(s=s, d=d), timeout=30).read()
            except Exception:
                miss.touch()
                continue
            z = zipfile.ZipFile(io.BytesIO(b))
            raw = z.read(z.namelist()[0]).decode()
            rows = [r.split(",") for r in raw.strip().splitlines() if r[:1].isdigit()]
            k = pd.DataFrame({"minute": [int(r[0]) // 60000 for r in rows], "l": [float(r[3]) for r in rows], "c": [float(r[4]) for r in rows]})
            k.to_parquet(f)
            time.sleep(0.2)


def bn_bars(c) -> pd.DataFrame | None:
    fs = sorted(CACHE.glob(f"{bn_sym(c)}-*.parquet"))
    if not fs:
        return None
    return pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("minute").set_index("minute").sort_index()


def events_for(hl: pd.DataFrame, bn: pd.DataFrame, coin: str) -> list[dict]:
    """hl: rows of one coin (minute, l, c). Split at gaps > GAP min; never carry across. Quote from close[m] valid in minute m+2."""
    hl = hl.set_index("minute").sort_index()
    seg = np.cumsum(np.diff(hl.index.to_numpy(), prepend=hl.index[0]) > GAP)
    out = []
    Hs, Ds = PRE["H_min"], PRE["d_bp"]
    for _, s in hl.groupby(seg):
        idx = np.arange(s.index[0], s.index[-1] + 1)
        if len(idx) < PRE["warmup_min"] + max(Hs) + 2:
            continue
        s = s.reindex(idx)
        b = bn.reindex(idx)
        hc = s["c"].ffill().to_numpy(float)
        hl_lo = s["l"].to_numpy(float)
        bc = b["c"].ffill().to_numpy(float)
        bl = b["l"].to_numpy(float)
        # basis: trailing median of HL/BN close ratio over the warmup window (known at m)
        ratio = pd.Series(hc / bc).rolling(PRE["warmup_min"], min_periods=PRE["warmup_min"] // 2).median().to_numpy()
        for ref_name, ref in (("bn", bc * ratio), ("own", hc)):
            for d in Ds:
                bid = np.full(len(idx), np.nan)
                bid[2:] = (ref * (1 - d * 1e-4))[:-2]
                hit = np.where(hl_lo <= bid * (1 - THROUGH))[0]
                lock = -1
                for t in hit:
                    if t <= lock or t + max(Hs) >= len(idx) or t < PRE["warmup_min"]:
                        continue
                    lock = t + PRE["lock_min"]
                    e = {"coin": coin, "ref": ref_name, "d": d, "minute": int(idx[t]), "bid": bid[t],
                         "bn_low_through": bool(bl[t] * ratio[t] <= bid[t]),
                         "hl_gap_bp": float((hl_lo[t] / (bl[t] * ratio[t]) - 1) * 1e4) if bl[t] == bl[t] else np.nan}
                    for H in Hs:
                        ex = hc[t + H]
                        e[f"net_{H}"] = float((np.log(ex / bid[t]) - FEE_IN - FEE_OUT - SLIP) * 1e4)
                    out.append(e)
    return out


def summarize(ev: pd.DataFrame, label: str) -> list[dict]:
    rows = []
    for (ref, d), g in ev.groupby(["ref", "d"]):
        for H in PRE["H_min"]:
            x = g[f"net_{H}"]
            day = g.assign(day=(g["minute"] // 1440)).groupby("day")[f"net_{H}"].sum()
            t = float(day.mean() / day.std(ddof=1) * np.sqrt(len(day))) if len(day) > 1 and day.std() > 0 else np.nan
            top3 = float(day.sort_values(ascending=False).head(3).sum() / x.sum()) if x.sum() > 0 else np.nan
            rows.append({"sample": label, "ref": ref, "d": int(d), "H": H, "n": int(len(x)), "days": int(len(day)),
                         "mean": round(float(x.mean()), 1), "median": round(float(x.median()), 1), "day_t": round(t, 2),
                         "top3": None if top3 != top3 else round(top3, 2), "hl_only": round(float((~g["bn_low_through"]).mean()), 2)})
    return rows


def main():
    confirm = "--confirm" in sys.argv
    f = hl_flow()
    f["ts"] = pd.to_datetime(f["minute"] * 60, unit="s", utc=True)
    f = f[f["ts"] < CONF_END]
    coins = sorted(f["coin"].unique())
    days = pd.date_range(f["ts"].min().normalize(), CONF_END - pd.Timedelta("1D"), freq="D").strftime("%Y-%m-%d")
    if "--download" in sys.argv:
        download(coins, days)
        return
    # gap distribution (mechanism): HL 1-min low vs Binance 1-min low (basis-adjusted) on explore, all coin-minutes
    ev, gaps = [], []
    for c in coins:
        bn = bn_bars(c)
        if bn is None:
            continue
        g = f[f["coin"] == c]
        g = g[(g["ts"] >= EXP_END) if confirm else (g["ts"] < EXP_END)]
        if len(g) < 2000:
            continue
        ev += events_for(g[["minute", "l", "c"]], bn, c)
        j = g.set_index("minute")[["l", "c"]].join(bn.add_suffix("_bn"), how="inner")
        r = (j["c"] / j["c_bn"]).rolling(1440, min_periods=720).median()
        gaps.append(((j["l"] / (j["l_bn"] * r) - 1) * 1e4).dropna())
    gp = pd.concat(gaps)
    qs = {f"q{q}": round(float(gp.quantile(q / 1000)), 1) for q in (1, 10, 100, 500)}
    ev = pd.DataFrame(ev)
    label = "confirm" if confirm else "explore"
    rows = summarize(ev, label) if len(ev) else []
    res = {"sample": label, "coin_minutes": int(len(gp)), "hl_low_minus_bn_low_bp": qs, "rows": rows}
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old[label] = res
    OUT.write_text(json.dumps(old, indent=1))
    (ROOT / "research" / "studies" / f"hll2.{label}.csv").write_text(ev.to_csv(index=False) if len(ev) else "")
    print(label, "coin-minutes", len(gp), "HL low - BN low (bp) quantiles", qs)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
