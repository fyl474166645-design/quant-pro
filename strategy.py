import pandas as pd
import numpy as np
from datetime import time

def signal(bars, day, cutoff):
    """5-minute bars labelled by end time, unadjusted, one symbol."""
    b=bars.copy()
    b["时间"]=pd.to_datetime(b["时间"])
    b=b[(b["时间"]<=cutoff)&(b["时间"].dt.date==day)].sort_values("时间")
    b["收盘"]=pd.to_numeric(b["收盘"],errors="raise")
    if b["时间"].duplicated().any() or not (b["收盘"]>0).all() or not np.isfinite(b["收盘"]).all():
        raise ValueError("invalid bars")
    expected=pd.date_range(str(day)+" 09:35",str(day)+" 11:30",freq="5min").append(pd.date_range(str(day)+" 13:05",str(day)+" 15:00",freq="5min"))
    expected=expected[expected<=cutoff]
    if list(b["时间"])!=list(expected):
        raise ValueError("missing or unexpected 5-minute bars")
    k=b.set_index("时间")["收盘"].resample("10min",closed="right",label="right").agg(["last","count"])
    k=k[(k["count"]==2)&(k.index<=cutoff)]
    ma=k["last"].rolling(5).mean().dropna()
    if len(ma)<3 or ma.index[-1]!=cutoff:
        raise ValueError("insufficient completed bars")
    a,c,d=map(float,ma.iloc[-3:])
    return {"ma_previous2":a,"ma_previous":c,"ma_now":d,"turn":bool(d>c and c<=a),"close":float(k["last"].iloc[-1]),"series":[{"time":t.isoformat(),"close":float(v),"ma5":float(ma.loc[t]) if t in ma.index else None} for t,v in k["last"].items()]}

def first_red(yesterday,today):
    return yesterday<0 and today>0
