"""T0a: live paper book vs a backtest replay of exactly the live period (tracking check).

For every non-retired single-entry shadow book on HL, Binance or both (pair books since LVP 11-28: venue_pair.live_panel, mean leg fee):
re-run the strategy on the same 4h panel the live engine uses, with the live engine's weight clipping (apply_risk) and the
shadow book's band (min order / shadow equity), starting flat at the book's first rebalance bar, and compare with the live
equity series day by day:
  ret      cumulative return over the common days (live vs backtest)
  corr     correlation of daily returns;  te = std of the daily difference (bp/day)
  cost     trading cost as % of equity: live = fees + (fill - mid) slippage from the fills table; bt = fee + slippage_model
  fund     funding as % of equity (live funding table vs the panel's funding; Binance live panels carry no funding, so bt=0 there)
  turn     traded notional / equity (sum over the period)
  wcorr    correlation of live position weights (last equity snapshot) with the backtest's held weights at the last bar
A large gap is a bug or a bad cost model until proven otherwise (CLAUDE.md T0a). The universe is the point-in-time one recorded by paper.record_universe where it exists (from 2026-11-17); before that
an approximation (today's list), which on Binance adds coins that only joined the top-volume list later. Read-only: no API calls, no registry lines
(a replay of the live period is bookkeeping, not an experiment).

Replays use the CURRENT config params: after a param change (e.g. the 2026-11-17 5% cap on the Binance x-sec books) compare
only days after the change.

--since YYYY-MM-DD restricts returns / costs / turnover to days after that date (the replay still starts at the book's first bar, so
its positions are warmed up). Use it after a param change or for the point-in-time-universe era (`--since 2026-11-18`).
--daily prints the day-by-day live and replay returns.

--main replays the MAIN books instead (LVB 2026-11-28): main_scale x sum(alloc x each live entry's last saved target), apply_risk,
band = min order / the book's own equity; overlay-sleeve (ladder) fills are excluded from its costs and counted in sleeve_fills.
Current allocs / main_scale are used: compare only days after the last alloc or main_scale change (--since).

usage: python -m scripts.live_vs_backtest [--main] [--since YYYY-MM-DD] [--daily] [book ...]
"""
from __future__ import annotations

import argparse
import json
import sqlite3

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data, paper as P, venue_bn
from kripto.strategies import REGISTRY, bars_per_day

MIN_ORDER = {"hl": 10.0, "bn": 5.0, "pair": 10.0}


def _db():
    return sqlite3.connect(f"file:{P.DB}?mode=ro", uri=True)


def live_universe(c, venue: str) -> list[str]:
    """Approximation of the live engine's universe (it drifts hourly): HL = the first LIVE_UNIVERSE names of the latest
    ctx snapshot (same order as paper.refresh_data); Binance = live kline files with a bar in the last day. Plus every
    coin any book of that venue ever traded."""
    traded = set(pd.read_sql("select distinct coin from fills", c)["coin"])
    if venue == "pair":   # LVP 11-28: HL coins with a Binance live file (venue_pair.run's list, before its exchangeInfo filter)
        # PCS 12-06: live candidates are now the HL universe with a Binance perp (no Binance top-list filter); this replay keeps every coin with both
        # files (a superset; fspread_hold's own top_n liquidity rank selects). Approximation: the HL universe is per day in live, one set here.
        from kripto import venue_pair
        return sorted(f.stem for f in venue_pair.HL_CANDLES.glob("*.parquet") if (venue_bn.LIVE_DIR / f"{data.hl_to_bn(f.stem)}.parquet").exists())
    if venue == "bn":
        now = pd.Timestamp.now("UTC")
        coins = [f.stem for f in venue_bn.LIVE_DIR.glob("*.parquet")
                 if now - pd.Timestamp(f.stat().st_mtime, unit="s", tz="UTC") < pd.Timedelta(days=1)]
        return sorted(set(coins) | (traded & {f.stem for f in venue_bn.LIVE_DIR.glob("*.parquet")}))
    ctx = pd.read_parquet(sorted((data.DATA / "hl" / "ctx").glob("*.parquet"))[-1])
    last = ctx[ctx["ts"] == ctx["ts"].max()]["name"].tolist()[:P.LIVE_UNIVERSE]
    have = {f.stem for f in (data.DATA / "hl" / f"candles_{P.LIVE_INTERVAL}").glob("*.parquet")}
    return sorted((set(last) | traded) & have)


def recorded_universe(venue: str) -> dict[pd.Timestamp, list[str]]:
    c = _db()
    try:
        rows = c.execute("select bar, coins from universe where venue=?", (venue,)).fetchall()
    except sqlite3.OperationalError:
        return {}
    return {pd.Timestamp(b): json.loads(cs) for b, cs in rows}


def daily_live(c, book: str) -> pd.Series:
    """Equity at the first snapshot of each UTC day (taken right after the 00:xx rebalance), as a series by day."""
    eq = pd.read_sql("select ts, equity from equity where book=? order by ts", c, params=(book,))
    eq["ts"] = pd.to_datetime(eq["ts"], utc=True)
    eq["day"] = eq["ts"].dt.floor("D")
    return eq.groupby("day")["equity"].first()


def entry_targets(name: str, sc: dict, venue: str, panel: dict, start_bar: pd.Timestamp) -> pd.DataFrame:
    """One entry's raw target rows as live computed them (point-in-time universe where recorded), before apply_risk."""
    fn = REGISTRY[sc.get("strategy", name.split("@")[0])]
    w = fn(panel, **sc.get("params", {}))
    univ = recorded_universe(venue)
    if univ:   # point-in-time universe (paper.record_universe, since 2026-11-17): recompute each bar's row on what live saw
        sets: dict[tuple, list] = {}
        for b, cs in univ.items():
            if b in w.index and b >= start_bar:
                sets.setdefault(tuple(cs), []).append(b)
        for cs, bars in sets.items():
            cols = [x for x in cs if x in panel["close"].columns]
            sub = fn({k: v[cols] for k, v in panel.items()}, **sc.get("params", {}))
            w.loc[bars] = sub.loc[bars].reindex(columns=w.columns).to_numpy()
    return w


def _panel(venue: str, coins: list[str]) -> dict:
    if venue == "pair":
        from kripto import venue_pair
        return venue_pair.live_panel(coins)
    return venue_bn.live_panel(coins) if venue == "bn" else P.live_panel(coins)


def main_targets(parts: list[tuple[float, pd.DataFrame]], scale: float) -> pd.DataFrame:
    """paper.run_books' main-book blend: scale x sum(alloc x the entry's LAST SAVED target), where a bar on which an entry produced no
    row keeps its previous one (the `targets` table) and a produced row's NaNs are 0."""
    cols = sorted(set().union(*[set(w.columns) for _, w in parts]))
    idx = parts[0][1].index
    tot = pd.DataFrame(0.0, idx, cols)
    for a, w in parts:
        w = w.reindex(index=idx, columns=cols)
        have = w.notna().any(axis=1)
        w = w.mask(have, w.fillna(0.0), axis=0)
        tot = tot + a * w.ffill().fillna(0.0)
    any_row = pd.concat([w.reindex(idx).notna().any(axis=1) for _, w in parts], axis=1).any(axis=1).cummax()
    return (tot * scale).where(any_row, np.nan, axis=0)


# SMXB (2026-11-28 15:02 UTC): the live small: twins ROUND a target >= half the effective minimum up to it (paper.round_targets_to_min).
# Before this the replay only zeroed sub-minimum targets, so from 11-29 small:main_bn's replay held a different book than live
# (retro 11-29: corr .69, turnover .15 vs .63). Pair books are not rounded here (both legs to the larger minimum; see venue_pair).
ROUND_FROM = pd.Timestamp("2026-11-28 15:02", tz="UTC")


def round_rows(w: pd.DataFrame, close: pd.DataFrame, venue: str, eq0: float, since: pd.Timestamp = ROUND_FROM, mult: float = 1.0) -> pd.DataFrame:
    """Apply the live SMX round-to-minimum rule to target rows at or after `since` (HL $10; Binance each symbol's effective minimum)."""
    filt = venue_bn.symbol_filters(None, max_age_h=1e9) if venue == "bn" else {}
    w = w.copy()
    for t in w.index[w.index >= since]:
        row = w.loc[t]
        if not row.notna().any():
            continue
        px = close.reindex(columns=w.columns).loc[:t].ffill().iloc[-1] if t >= close.index[0] else pd.Series(dtype=float)
        if venue == "bn":
            mins = {c: P.effective_min(filt.get(c, {}).get("min_notional", 5.0), filt.get(c, {}).get("step", 0.0), float(px.get(c, np.nan)))
                    for c in row.index if np.isfinite(px.get(c, np.nan))}
        else:
            mins = {c: MIN_ORDER[venue] for c in row.index}
        w.loc[t] = P.round_targets_to_min(row.fillna(0.0), eq0, mins, P.venue_caps(json.loads((P.ROOT / "config" / "risk.json").read_text()), venue, mult) if t + (close.index[1] - close.index[0]) >= CAPS_FROM else None).where(row.notna())
    return w


def static_cap_mult(c, book: str, risk: dict) -> float:
    """LE5: paper.cap_mult at the books' START equities (live uses the latest; the split's 40-60 band keeps the ratio near 2)."""
    for members in risk.get("kill_groups", {}).values():
        if book in members:
            eq = {m: float((c.execute("select start_equity from books where name=?", (m,)).fetchone() or [0.0])[0]) for m in members}
            return max(1.0, sum(eq.values()) / eq[book]) if eq.get(book, 0) > 0 else 1.0
    return 1.0


# LE4/LE5 (2026-12-04): single-name caps live from the trader run started 11:13 UTC; a target row decided (bar close) before that traded uncapped.
CAPS_FROM = pd.Timestamp("2026-12-04 11:13", tz="UTC")


def live_rule_targets(w: pd.DataFrame, close: pd.DataFrame, eq: float, mins: dict, steps: dict, band: float) -> pd.DataFrame:
    """Held weights after paper.rebalance's per-trade rule on each target row: units d = target - held, rounded toward zero to the
    step; skipped if |d| x mark < max(min, band x eq) unless the target is 0 (close in full). Equity is held at eq (start equity;
    the replay's books are weeks old, so the error is the book's return x the band). Rows of NaN stay NaN (no rebalance)."""
    px = close.reindex(index=w.index, columns=w.columns).ffill()
    u = dict.fromkeys(w.columns, 0.0)
    out = w.copy()
    for t in w.index:
        row = w.loc[t]
        if not row.notna().any():
            continue
        for c in w.columns:
            m = float(px.at[t, c]) if pd.notna(px.at[t, c]) else np.nan
            if not np.isfinite(m) or m <= 0:
                continue
            tgt = 0.0 if pd.isna(row[c]) else float(row[c]) * eq / m
            cur = u[c]
            closing = abs(cur) > 1e-12 and (abs(tgt) < 1e-12 or (tgt * cur < 0 and abs(tgt) * m < mins.get(c, 5.0)))
            d = -cur if closing else venue_bn.round_step(tgt - cur, steps.get(c, 0.0))
            if d == 0 or (abs(d) * m < max(mins.get(c, 5.0), band * eq) and not closing):
                continue
            u[c] = cur + d
        out.loc[t] = pd.Series({c: u[c] * float(px.at[t, c]) / eq if pd.notna(px.at[t, c]) else 0.0 for c in w.columns})
    return out


def run_replay(w: pd.DataFrame, panel: dict, venue: str, start_bar: pd.Timestamp, risk: dict, eq0: float, small: bool = False, mult: float = 1.0):
    """mult = paper.cap_mult at the start equities (kill-group members: group / own; LE5). Caps only on rows decided after CAPS_FROM."""
    bar = panel["close"].index[1] - panel["close"].index[0]
    v = venue if venue in ("hl", "bn") else None
    w = w.apply(lambda row: P.apply_risk(row, risk, v if row.name + bar >= CAPS_FROM else None, mult) if row.notna().any() else row, axis=1)
    if small and venue in ("hl", "bn"):
        w = round_rows(w, panel["close"], venue, eq0, mult=mult)
    w.loc[w.index < start_bar] = np.nan                   # flat until the live book's first rebalance bar
    if venue == "bn":   # SPBN b (12-27): live's per-trade rule (paper.rebalance with venue_bn filters): size rounded toward zero to the
        # symbol's step, skipped when < max(symbol MIN_NOTIONAL, band) unless closing. Replaces LVB 11-28's zeroing of sub-minimum
        # targets, which missed the step (BTC $49 on a $500 book: 54 % of split@bn's turnover gap) and the band trims. Disk cache only.
        filt = venue_bn.symbol_filters(None, max_age_h=1e9)
        w = live_rule_targets(w, panel["close"], eq0, {c: filt.get(c, {}).get("min_notional", 5.0) for c in w.columns},
                              {c: filt.get(c, {}).get("step", 0.0) for c in w.columns}, P.no_trade_frac())
    bpd = bars_per_day(panel["close"].index)
    slip = bt.slippage_model(panel["volume"], bpd)
    fee = {"bn": 0.0005, "pair": (0.0005 + bt.TAKER_FEE) / 2}.get(venue, bt.TAKER_FEE)   # pair: the two legs' mean taker fee
    res = bt.run(w, panel["close"], panel.get("funding"), slip, band=0.0 if venue == "bn" else max(MIN_ORDER[venue] / eq0, P.no_trade_frac()), fee=fee)   # LDD 11-29: live skips trades < max(min, .01 x equity)
    res.target = w   # targets incl. the last bar's rebalance (res.weights = held DURING a bar, i.e. before it)
    return res, panel


def replay(name: str, sc: dict, venue: str, start_bar: pd.Timestamp, coins: list[str], risk: dict, eq0: float):
    panel = _panel(venue, coins)
    return run_replay(entry_targets(name, sc, venue, panel, start_bar), panel, venue, start_bar, risk, eq0)


MAIN_BOOKS = {"hl": "main", "bn": "main_bn", "pair": "main@pair"}


def split_row(a: tuple[pd.Series, pd.Series], b: tuple[pd.Series, pd.Series], s: float) -> dict | None:
    """SVB4 (insilico 2026-12-01): the steady-vol split (backlog SVB) before it is a book: live = s x (.5 main + .5 main_bn) daily
    ledger returns (= scripts.split_line's virtual line), replay = the same on the two books' replays. a, b = (live, replay) per book.
    When split@hl / split@bn exist, replay them as main books instead (research/is3/svb_spec.json tracker)."""
    days = a[0].index.intersection(b[0].index)
    if len(days) < 3:
        return None
    lv = s * (0.5 * a[0].reindex(days) + 0.5 * b[0].reindex(days))
    bt_ = s * (0.5 * a[1].reindex(days) + 0.5 * b[1].reindex(days))
    return {"book": f"split x{s:.2f} (virtual)", "days": len(days), "ret_live%": round(100 * ((1 + lv).prod() - 1), 2),
            "ret_bt%": round(100 * ((1 + bt_).prod() - 1), 2), "corr": round(float(lv.corr(bt_)), 2), "te_bp": round(1e4 * float((lv - bt_).std()), 1)}


def main(only: list[str], since: str | None = None, daily: bool = False, mains: bool = False):
    """Shadow books (default) or, with mains=True, the main books and their small twins (LVB, 2026-11-28)."""
    since_ts = pd.Timestamp(since, tz="UTC") if since else None
    cfg, risk = P.load_cfg()
    c = _db()
    rows, pairs = [], {}
    jobs = []   # (book, venue, build(panel, start_bar) -> raw targets, coins)
    if not mains:
        for name, sc in cfg.items():
            venue = P.venue_of(sc)
            if sc.get("status") == "retired" or venue not in ("hl", "bn", "pair") or sc.get("no_klines"):   # no_klines (T6L): not a function of the panel; tracker = backlog T6L
                continue
            if only and f"shadow:{name}" not in only and name not in only:
                continue
            jobs.append((f"shadow:{name}", venue, lambda pn, sb, name=name, sc=sc, venue=venue: entry_targets(name, sc, venue, pn, sb)))
    else:
        for venue, mb in MAIN_BOOKS.items():
            live_e = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == venue and sc.get("status") in ("incubation", "active")
                      and sc.get("alloc", 0) > 0}
            if not live_e:
                continue
            scale = float(risk.get("main_scale", {}).get(mb, 1.0))
            build = lambda pn, sb, live_e=live_e, scale=scale, venue=venue: main_targets(
                [(sc["alloc"], entry_targets(n, sc, venue, pn, sb)) for n, sc in live_e.items()], scale)
            for book in (mb, f"small:{mb}"):
                if not only or book in only:
                    jobs.append((book, venue, build))
            # SVB6 c: extra allocation books of the same mix (the split, risk.alloc_books), replayed x main_scale x split_scale,
            # exactly as paper.run_books sizes them
            for xb in risk.get("alloc_books", {}).get(mb, {}):
                xs = scale * float(risk.get("split_scale", 1.0))
                xbuild = lambda pn, sb, live_e=live_e, xs=xs, venue=venue: main_targets(
                    [(sc["alloc"], entry_targets(n, sc, venue, pn, sb)) for n, sc in live_e.items()], xs)
                for book in (xb, f"small:{xb}"):
                    if not only or book in only:
                        jobs.append((book, venue, xbuild))
    for book, venue, build in jobs:
        reb = pd.read_sql("select bar from rebalances where book=? order by bar", c, params=(book,))
        if reb.empty:
            continue
        start_bar = pd.Timestamp(reb["bar"].iloc[0])
        eq0 = float(pd.read_sql("select start_equity from books where name=?", c, params=(book,)).iloc[0, 0])
        fills = pd.read_sql("select * from fills where book=?", c, params=(book,))
        fund = pd.read_sql("select * from funding where book=?", c, params=(book,))
        sleeve = fills["reason"].fillna("").str.startswith("ladder")   # overlay sleeve fills (kripto/ladder.py): not part of the replayed mix
        coins = live_universe(c, venue)
        try:
            panel = _panel(venue, coins)
            res, panel = run_replay(build(panel, start_bar), panel, venue, start_bar, risk, eq0, small=P.rounds_to_min(book, risk),   # SRU: the replay rounds exactly the books live rounds
                                    mult=static_cap_mult(c, book, risk))
        except Exception as e:
            print(f"{book}: replay failed: {e!r}")
            continue
        live = daily_live(c, book)
        # backtest: bar t's return is realised at t + bar; group by that close time's UTC day
        bar = panel["close"].index[1] - panel["close"].index[0]
        r = res.returns[res.returns.index >= start_bar]
        # live equity on day D (first snapshot, ~00:10) closes the return of day D-1 (00:00 -> 24:00 bar closes),
        # so a bar closing in (D-1 00:00, D 00:00] belongs to live day D
        r.index = r.index + bar - pd.Timedelta(microseconds=1)
        bt_day = (1 + r).groupby(r.index.floor("D") + pd.Timedelta(days=1)).prod() - 1
        live_ret = live.pct_change().dropna()
        days = live_ret.index.intersection(bt_day.index)
        days = days[days > live.index[0]]
        sel = res.costs.index >= start_bar
        if since_ts is not None:      # a live day D's return closes the bars of D-1: keep days strictly after `since`
            days = days[days > since_ts]
            sel &= res.costs.index >= since_ts
            keep = pd.to_datetime(fills["ts"], utc=True, format="ISO8601") >= since_ts
            fills, sleeve = fills[keep], sleeve[keep]
            fund = fund[pd.to_datetime(fund["ts"], utc=True, format="ISO8601") >= since_ts]
        if len(days) == 0:
            continue
        lr, br = live_ret.reindex(days), bt_day.reindex(days)
        pairs[book] = (lr, br)
        eq_mean = float(live.mean())
        mf = fills[~sleeve]
        live_fee = float(mf["fee"].sum())
        live_slip = float((mf["size"] * (mf["px"] - mf["mid"])).sum())
        if daily:
            print(book)
            print((100 * pd.DataFrame({"live%": lr, "bt%": br, "diff%": lr - br})).round(2).to_string())
        row = {
            "book": book, "days": len(days),
            "ret_live%": round(100 * ((1 + lr).prod() - 1), 2), "ret_bt%": round(100 * ((1 + br).prod() - 1), 2),
            "corr": round(float(lr.corr(br)), 2) if len(days) > 2 else None,
            "te_bp": round(1e4 * float((lr - br).std()), 1) if len(days) > 2 else None,
            "cost_live%": round(100 * (live_fee + live_slip) / eq_mean, 3),
            "cost_bt%": round(100 * float(res.costs[sel].sum()), 3),
            "fund_live%": round(100 * float(fund["amount"].sum()) / eq_mean, 3),
            "fund_bt%": round(100 * float(res.funding[sel].sum()), 3),
            "turn_live": round(float((mf["size"].abs() * mf["px"]).sum()) / eq_mean, 2),
            "turn_bt": round(float(res.turnover[sel].sum()), 2),
            "wcorr": wcorr(c, book, res, panel),
        }
        if sleeve.any():
            row["sleeve_fills"] = int(sleeve.sum())
            row["sleeve_turn"] = round(float((fills.loc[sleeve, "size"].abs() * fills.loc[sleeve, "px"]).sum()) / eq_mean, 3)
        rows.append(row)
    if mains and "main" in pairs and "main_bn" in pairs and not risk.get("alloc_books"):   # the real split books replace the virtual row
        from scripts import split_line
        sc = float(risk.get("split_scale") or split_line.steady_scale() or 1.0)
        r = split_row(pairs["main"], pairs["main_bn"], sc)
        if r:
            rows.append(r)
    out = pd.DataFrame(rows)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(out.to_string(index=False))
    if mains:   # MBT 11-28: a replay with today's allocs over days traded under an older mix shows a fake gap (main_bn turnover 1.45 vs 2.07)
        last = _last_config_change()
        if last and (since_ts is None or since_ts < last):
            print(f"NOTE: config/strategies.json or risk.json last changed {last.date()}: days before it may have traded an older mix or main_scale (check `git log -p config/` for which venue) and use --since <that day>")
    return out


def _last_config_change() -> pd.Timestamp | None:
    import subprocess
    try:
        iso = subprocess.check_output(["git", "log", "-1", "--format=%cI", "--", "config/strategies.json", "config/risk.json"],
                                      cwd=P.ROOT if hasattr(P, "ROOT") else None, text=True).strip()
        return pd.Timestamp(iso).tz_convert("UTC") if iso else None
    except Exception:
        return None


def wcorr(c, book: str, res, panel) -> float | None:
    """Live weights now vs backtest weights held during the last bar (same coins)."""
    pos = pd.read_sql("select coin, size from positions where book=?", c, params=(book,)).set_index("coin")["size"]
    if pos.empty:
        return None
    px = panel["close"].ffill().iloc[-1]
    eq = float(pd.read_sql("select equity from equity where book=? order by ts desc limit 1", c, params=(book,)).iloc[0, 0])
    lw = (pos * px.reindex(pos.index)).dropna() / eq
    # live positions are AFTER the last bar's rebalance; res.weights is held DURING a bar (before it), so compare with the
    # last target row (the 2026-11-17 blend check: 0.32 against held weights, a timing artefact, not a bug)
    bw = res.target.ffill().iloc[-1].fillna(0.0)
    allc = lw.index.union(bw[bw != 0].index)
    a, b = lw.reindex(allc).fillna(0), bw.reindex(allc).fillna(0)
    return round(float(a.corr(b)), 2) if len(allc) > 2 else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("books", nargs="*")
    ap.add_argument("--since")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--main", action="store_true", help="the main books (main, main_bn + small twins) instead of the shadows")
    a = ap.parse_args()
    main(a.books, a.since, a.daily, a.main)
