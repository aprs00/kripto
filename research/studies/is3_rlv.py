"""RLV a (insilico 11-30): live realised daily vol of the main books from the ledger (scripts.ledger_decomp, daily UTC first marks = one common clock),
whole live window and since composition changes, with a chi-square 90 % interval; vs the 25 % target and the RLGW 30 % trigger.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlv -> research/is3/rlv_a.json"""
import json
import numpy as np
from scipy import stats
from kripto import paper as P
from scripts.ledger_decomp import decompose


def vol_ci(r, q=(0.05, 0.95)):
    r = np.asarray(r, float)
    n = len(r)
    if n < 3:
        return None
    s = r.std(ddof=1) * np.sqrt(365)
    lo = s * np.sqrt((n - 1) / stats.chi2.ppf(q[1], n - 1))
    hi = s * np.sqrt((n - 1) / stats.chi2.ppf(q[0], n - 1))
    return {"n": n, "vol": round(float(s), 4), "ci90": [round(float(lo), 4), round(float(hi), 4)], "mean_d_bp": round(float(r.mean() * 1e4), 1)}


def main():
    st = P.Store()
    out = {}
    for book, cuts in (("main_bn", ("2026-11-26", "2026-11-30")), ("main", ("2026-11-26",)), ("main@pair", ("2026-11-26",)),
                       ("small:main_bn", ()), ("small:main", ())):
        d = decompose(st, book)
        if d.empty:
            continue
        r = (d["d_eq"] / d["equity"])
        pr = (d["price"] / d["equity"])
        o = {"first_day": str(d.index[0].date()), "last_day": str(d.index[-1].date()), "all": vol_ci(r), "price_only": vol_ci(pr)}
        for c in cuts:
            o[f"since_{c}"] = vol_ci(r.loc[c:])
        o["trigger_30"] = bool(o["all"] and o["all"]["vol"] > 0.30)
        o["ci_low_above_25"] = bool(o["all"] and o["all"]["ci90"][0] > 0.25)
        out[book] = o
        print(book, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/rlv_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
