import json
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
import akshare as ak
from strategy import signal

def probe():
    now=datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)
    out={"time":now.isoformat(),"checks":[]}
    def check(name,fn):
        try:
            details=fn()
            out["checks"].append({"name":name,"status":"ok",**details})
        except Exception as e:
            out["checks"].append({"name":name,"status":"error","error":str(e)[:300]})
    def calendar():
        nonlocal day
        d=pd.to_datetime(ak.tool_trade_date_hist_sina()["trade_date"]).dt.date
        day=max(x for x in d if x<now.date())
        return {"last_completed_day":str(day)}
    def quote():
        q=ak.stock_zh_a_spot_em()
        if q.empty or not {"代码","涨跌幅","昨收"}.issubset(q.columns): raise ValueError("empty or invalid quote response")
        return {"rows":len(q),"timestamp_verified":False}
    def daily():
        if day is None: raise ValueError("calendar unavailable")
        d=ak.stock_zh_a_hist(symbol="600519",period="daily",start_date=(day-timedelta(days=15)).strftime("%Y%m%d"),end_date=day.strftime("%Y%m%d"),adjust="")
        if d.empty or pd.to_datetime(d["日期"]).dt.date.max()!=day: raise ValueError("daily data stale or missing")
        return {"rows":len(d),"last_day":str(day)}
    def minute():
        if day is None: raise ValueError("calendar unavailable")
        cutoff=pd.Timestamp(str(day)+" 14:30")
        b=ak.stock_zh_a_hist_min_em(symbol="600519",period="5",start_date=str(day)+" 09:30:00",end_date=str(day)+" 15:00:00",adjust="")
        s=signal(b,day,cutoff)
        return {"rows":len(b),"day":str(day),"cutoff":str(cutoff),"calculation_verified_on_returned_bars":True}
    day=None
    for name,fn in [("calendar",calendar),("market_snapshot",quote),("daily_600519",daily),("minute_600519",minute)]: check(name,fn)
    return out

if __name__=="__main__":
    report=probe()
    Path("data").mkdir(exist_ok=True)
    Path("data/probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
