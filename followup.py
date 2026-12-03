"""Observe next-session prices for archived live signals, not executed trades."""
import json, math, re, time
from datetime import datetime, time as dt_time
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
import akshare as ak

def study():
    now=datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)
    report={"time":now.isoformat(),"source":"AKShare / Sina","type":"signal_reference_return_not_trade","rows":[],"errors":[]}
    root=Path("data")
    root.mkdir(exist_ok=True)
    try:
        days=sorted(pd.to_datetime(ak.calendar_trade_date_hist_sina()["trade_date"]).dt.date.unique())
        if now.date() not in days or now.time()<dt_time(11,30):
            report["status"]="outside_window"
            return report
        prev=days[days.index(now.date())-1]
        records=[]
        for p in sorted(root.glob(str(prev)+"T*.json")):
            d=json.loads(p.read_text(encoding="utf-8"))
            if d.get("mode")!="live_attempt" or not str(d.get("cutoff","")).startswith(str(prev)):
                continue
            for s in d.get("signals",[]):
                records.append((d,s))
        report["signal_count"]=len(records)
        cache={}
        for d,s in records[:40]:
            try:
                symbol=s["symbol"]
                if not re.fullmatch(r"(sh|sz|bj)\d{6}",symbol):
                    raise ValueError("invalid symbol")
                if symbol not in cache:
                    b=ak.stock_zh_a_hist_min_sina(symbol=symbol,period="5",adjust="")
                    b["day"]=pd.to_datetime(b["day"])
                    b=b[b["day"].dt.date==now.date()].sort_values("day")
                    if b["day"].duplicated().any():
                        raise ValueError("duplicate minute bars")
                    cache[symbol]=b
                    time.sleep(0.5)
                b=cache[symbol]
                ref=float(s["close"])
                if not math.isfinite(ref) or ref<=0: raise ValueError("invalid signal reference")
                row={"symbol":symbol,"name":s["name"],"signal_cutoff":d["cutoff"],"observed_at":s["observed_at"],"reference_price":ref,"date":str(now.date())}
                for t in ("09:45","10:00","10:30","11:30"):
                    x=b.loc[b["day"]==pd.Timestamp(str(now.date())+" "+t),"close"]
                    if len(x)==1 and math.isfinite(float(x.iloc[0])) and float(x.iloc[0])>0:
                        price=float(x.iloc[0])
                        row[t]={"price":price,"gross_reference_pct":(price/ref-1)*100}
                    else: row[t]=None
                report["rows"].append(row)
            except Exception as e:
                report["errors"].append(str(s.get("code",""))+": "+str(e)[:180])
        report["status"]="partial" if report["errors"] or len(records)>40 or any(any(r[t] is None for t in ("09:45","10:00","10:30","11:30")) for r in report["rows"]) else "observed" if records else "no_signals"
    except Exception as e:
        report["status"]="error";report["errors"].append(str(e)[:400])
    return report

if __name__=="__main__":
    d=study()
    p=Path("data")
    payload=json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)
    (p/"followup_latest.json").write_text(payload,encoding="utf-8")
    (p/("followup-"+d["time"].replace(":","-")+".json")).write_text(payload,encoding="utf-8")
    print(payload)
