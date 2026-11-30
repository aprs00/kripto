import pandas as pd, numpy as np, json
E=pd.read_parquet("data/is3/sqp_explore.parquet"); E["sq"]=((E.hi_move>0.30)|(E.ret>3*E.vol30)).astype(float)
g=E[(E.coin!="BTC")].dropna(subset=["retail_ls"]).copy()
g["rk"]=g.groupby("day").retail_ls.rank(pct=True)
g["qd"]=pd.cut(g.rk,[0,.2,.4,.6,.8,1.0],labels=False,include_lowest=True)
g["y"]=g.day.dt.year
out={"n_exBTC":len(g),"base":round(float(g.sq.mean()),4)}
t=g.groupby("qd").agg(sq=("sq","mean"),pnl=("short_pnl",lambda x: x.mean()*1e4),med=("short_pnl",lambda x: x.median()*1e4),n=("sq","size"))
out["within_day"]={int(k):{kk:round(float(v),4) for kk,v in r.items()} for k,r in t.iterrows()}
ty=g.groupby(["y","qd"]).sq.mean().unstack(); out["within_day_sq_by_year"]={int(y):[round(float(v),4) for v in r] for y,r in ty.iterrows()}
d=g.groupby(["day","qd"]).sq.mean().unstack(); x=(d[0]-d[4]).dropna()
out["bottom_minus_top_sq_dayclustered"]={"mean":round(float(x.mean()),4),"t":round(float(x.mean()/(x.std()/np.sqrt(len(x)))),2),"days":len(x)}
# pooled again without BTC
g["q"]=pd.qcut(g.retail_ls.rank(method="first"),5,labels=False)
out["pooled_exBTC_sq"]=[round(float(v),4) for v in g.groupby("q").sq.mean()]
out["pooled_exBTC_pnl"]=[round(float(v*1e4),1) for v in g.groupby("q").short_pnl.mean()]
print(json.dumps(out,indent=0)); json.dump(out,open("research/is3/sqp_a2.json","w"),indent=1)
