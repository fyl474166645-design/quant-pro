import json, os, time as clock
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
import akshare as ak
from strategy import signal,first_red

TZ=ZoneInfo("Asia/Shanghai")
def now(): return datetime.now(TZ).replace(tzinfo=None)
def scan():
    start=now()
    result={"started":start.isoformat(),"source":"AKShare / Eastmoney","status":"error","signals":[],"errors":[],"universe":0,"checked":0,"eligible":0,"minute_checked":0,"complete":False}
    try:
        cal=ak.calendar_trade_date_hist_sina()
        days=sorted(pd.to_datetime(cal["trade_date"]).dt.date.unique())
        if start.date() not in days:
            result["status"]="non_trading_day";return result
        idx=days.index(start.date())
        prev,prev2=days[idx-1],days[idx-2]
        cutoff=start.replace(second=0,microsecond=0,minute=start.minute//10*10)
        if cutoff.time() not in [time(14,30),time(14,40),time(14,50)]:
            result["status"]="outside_window";return result
        result["cutoff"]=cutoff.isoformat()
        quotes=ak.stock_zh_a_spot_em()
        result["universe"]=len(quotes)
        pool=quotes[pd.to_numeric(quotes["涨跌幅"],errors="coerce")>0].copy()
        pool=pool.sort_values("代码")
        result["eligible"]=len(pool)
        limit=int(os.getenv("SCAN_LIMIT","20"))
        for _,q in pool.head(limit).iterrows():
            if now()>=cutoff+timedelta(minutes=10):
                result["errors"].append("scan window expired");break
            code=str(q["代码"]).zfill(6)
            result["checked"]+=1
            try:
                daily=ak.stock_zh_a_hist(symbol=code,period="daily",start_date=prev2.strftime("%Y%m%d"),end_date=prev.strftime("%Y%m%d"),adjust="qfq")
                daily=daily.sort_values("日期")
                if list(pd.to_datetime(daily["日期"]).dt.date)!=[prev2,prev]:
                    raise ValueError("daily history missing")
                yesterday=float(daily["涨跌幅"].iloc[-1])
                if yesterday>=0: continue
                bars=ak.stock_zh_a_hist_min_em(symbol=code,start_date=str(start.date())+" 09:30:00",end_date=cutoff.strftime("%Y-%m-%d %H:%M:%S"),period="5",adjust="")
                s=signal(bars,start.date(),cutoff)
                result["minute_checked"]+=1
                ref=float(q["昨收"])
                today=(s["close"]/ref-1)*100
                if first_red(yesterday,today) and s["turn"]:
                    result["signals"].append({"code":code,"name":str(q["名称"]),"yesterday_pct":yesterday,"today_pct":today,**s})
            except Exception as e:
                result["errors"].append(code+": "+str(e)[:180])
            clock.sleep(.5)
        result["status"]="partial" if result["errors"] or result["checked"]<len(pool) else "ok"
        # Quote snapshot has no independently verified per-symbol timestamp; never claim complete coverage.
        result["complete"]=False
    except Exception as e:
        result["errors"].append(str(e)[:500])
    return result

if __name__=="__main__":
    result=scan()
    result["finished"]=now().isoformat()
    p=Path("data");p.mkdir(exist_ok=True)
    name=result["started"].replace(":","-")+".json"
    (p/name).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (p/"latest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
