import pandas as pd, numpy as np, json
from research.studies import is3_e2risk as RK, is3_lt40 as L4, ltn, lfl
from kripto import metrics as mx
SCH=np.array([.054,.054]+[.027]*7)
def kept(t, key):
    until, keep = [], []
    for tm, g in t.groupby("time", sort=True):
        until=[x for x in until if x>tm]
        if len(until)<5:
            g=g.sort_values(key).head(5).copy(); n=min(len(g),5-len(until)) if False else len(g)
            g["idx"]=len(until)+np.arange(1,len(g)+1); keep.append(g); until+=[tm+pd.Timedelta(minutes=60)]*len(g)
    return pd.concat(keep).reset_index(drop=True)
def acct(k):
    k=k[k.idx<=9]; r=k.net.to_numpy()*SCH[k.idx.to_numpy()-1]
    d=pd.Series(r,index=k.time.dt.floor('D')).groupby(level=0).sum()
    d=d.reindex(pd.date_range('2021-01-01','2023-12-31',freq='D',tz='UTC'),fill_value=0)
    return round(d.mean()*365*100,2), round(mx.sharpe(d,365),2), round(d.min()*100,2), len(k)
for nm,t in (('top20',RK.fills()),('top40',pd.concat([RK.fills(),L4.lt40_fills()]))):
    t=t[(t.time>='2021-01-01')&(t.time<='2023-12-31 23:59')].sort_values(['time','coin']).reset_index(drop=True)
    t=ltn.features(t); t['cold']=~(t.surge>2)
    multi=t.groupby('time').coin.transform('size')>1
    print(nm,'fills',len(t),'in multi-fill minutes',multi.sum(),'hot in those',(~t.cold[multi]).sum())
    print('  rank-first ', acct(kept(t,['rank'])))
    print('  surge-first', acct(kept(t,['cold','rank'])))
def daily(k,lo,hi):
    k=k[k.idx<=9]; r=k.net.to_numpy()*SCH[k.idx.to_numpy()-1]
    d=pd.Series(r,index=k.time.dt.floor('D')).groupby(level=0).sum()
    return d.reindex(pd.date_range(lo,hi,freq='D',tz='UTC'),fill_value=0)
for nm,t in (('top20',RK.fills()),('top40',pd.concat([RK.fills(),L4.lt40_fills()]))):
    t=t[(t.time>='2021-01-01')&(t.time<='2023-12-31 23:59')].sort_values(['time','coin']).reset_index(drop=True)
    t=ltn.features(t); t['cold']=~(t.surge>2)
    dd=daily(kept(t,['cold','rank']),'2021-01-01','2023-12-31')-daily(kept(t,['rank']),'2021-01-01','2023-12-31')
    nz=dd[dd.abs()>1e-12]
    print(nm,'days differing',len(nz),'sum %.2f%%'%(dd.sum()*100),'t %.2f'%(nz.mean()/(nz.std()/np.sqrt(len(nz)))), 'top3 share %.2f'%(nz.sort_values().iloc[-3:].sum()/dd.sum()))
