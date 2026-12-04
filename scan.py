import json, os, time as clock, math, re
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
import akshare as ak
from strategy import signal,first_red

TZ=ZoneInfo("Asia/Shanghai")
def now(): return datetime.now(TZ).replace(tzinfo=None)
def scan(replay=False):
    start=now()
    result={"started":start.isoformat(),"source":"AKShare / Sina","status":"error","signals":[],"errors":[],"universe":0,"checked":0,"eligible":0,"minute_checked":0,"complete":False}
    try:
        cal=ak.calendar_trade_date_hist_sina()
        days=sorted(pd.to_datetime(cal["trade_date"]).dt.date.unique())
        day=max(x for x in days if x<start.date()) if replay else start.date()
        result["mode"]="historical_sample" if replay else "live_attempt"
        if day not in days:
            result["status"]="non_trading_day";return result
        idx=days.index(day)
        prev,prev2=days[idx-1],days[idx-2]
        cutoff=start.replace(second=0,microsecond=0,minute=start.minute//10*10)
        if replay:
            cutoff=datetime.combine(day,time(14,30))
        if cutoff.time() not in [time(14,30),time(14,40),time(14,50)]:
            result["status"]="outside_window";return result
        result["cutoff"]=cutoff.isoformat()
        result["snapshot_timestamp_verified"]=False
        result["bar_cutoff_validation"]="strategy.signal requires exact completed bar timestamps for every evaluated symbol"
        result["snapshot_requested_at"]=now().isoformat()
        quotes=ak.stock_zh_a_spot_sina()
        if quotes.empty or not {"代码","名称","涨跌幅","昨收"}.issubset(quotes.columns):
            raise ValueError("invalid snapshot schema")
        result["snapshot_received_at"]=now().isoformat()
        result["universe"]=len(quotes)
        pool=quotes.copy()
        result["prefilter_note"]="No exclusion by untimestamped spot percentage; evaluate historical daily and cutoff bars instead."
        if replay:
            result["sample_note"]="current listing names used only for limited interface verification; not unbiased historical backtest"
        pool=pool.drop_duplicates("代码").sort_values("代码")
        # Round-robin across exchange groups, not just the first alphabetic market.
        pool=pool.assign(_market=pool["代码"].astype(str).str[:2])
        pool=pool.assign(_rank=pool.groupby("_market").cumcount()).sort_values(["_rank","_market"])
        result["eligible"]=len(pool)
        configured=int(os.getenv("SCAN_LIMIT","18" if replay else "0"))
        limit=len(pool) if configured==0 else max(1,configured)
        result["limit"]=limit
        result["duplicate_rows_removed"]=result["universe"]-len(pool)
        result["excluded_by_snapshot"]=0
        result["daily_valid"]=0
        result["evaluated"]=0
        result["failed"]=0
        result["market_counts"]={}
        # Rotate the bounded sample by cutoff, rather than repeatedly checking the same prefix.
        offset=0 if replay else ((cutoff.minute-30)//10)*min(limit,60)
        result["offset"]=offset
        if len(pool):
            offset%=len(pool)
            pool=pd.concat([pool.iloc[offset:],pool.iloc[:offset]])
        for _,q in pool.head(limit).iterrows():
            if not replay and now()>=cutoff+timedelta(minutes=10):
                result["errors"].append("scan window expired");break
            symbol=str(q["代码"]).lower().strip()
            code=symbol[-6:]
            result["checked"]+=1
            market=symbol[:2]
            result["market_counts"][market]=result["market_counts"].get(market,0)+1
            result.setdefault("sample_symbols",[]).append(symbol)
            try:
                if not re.fullmatch(r"(sh|sz|bj)\d{6}",symbol):
                    raise ValueError("unsupported symbol: "+symbol)
                daily=ak.stock_zh_a_hist_sina(symbol=symbol,start_date=prev2.strftime("%Y%m%d"),end_date=prev.strftime("%Y%m%d"),adjust="qfq").rename(columns={"date":"日期","close":"收盘"})
                daily=daily.sort_values("日期")
                if list(pd.to_datetime(daily["日期"]).dt.date)!=[prev2,prev]:
                    raise ValueError("daily history missing")
                p0,p1=map(float,daily["收盘"])
                if not all(math.isfinite(x) and x>0 for x in (p0,p1)):
                    raise ValueError("invalid daily close")
                yesterday=(p1/p0-1)*100
                result["daily_valid"]+=1
                if yesterday>=0:
                    result["not_yesterday_down"]=result.get("not_yesterday_down",0)+1
                    continue
                bars=ak.stock_zh_a_hist_min_sina(symbol=symbol,period="5",adjust="").rename(columns={"day":"时间","close":"收盘"})
                bars=bars[pd.to_datetime(bars["时间"]).dt.date==day]
                s=signal(bars,day,cutoff)
                result["minute_checked"]+=1
                ref=float(q["昨收"])
                if replay:
                    raw=ak.stock_zh_a_hist_sina(symbol=symbol,start_date=prev.strftime("%Y%m%d"),end_date=prev.strftime("%Y%m%d"),adjust="")
                    if len(raw)!=1 or pd.to_datetime(raw["date"]).dt.date.iloc[0]!=prev:
                        raise ValueError("historical reference unavailable")
                    ref=float(raw["close"].iloc[0])
                if not math.isfinite(ref) or ref<=0:
                    raise ValueError("invalid snapshot reference close")
                today=(s["close"]/ref-1)*100
                result["evaluated"]+=1
                if first_red(yesterday,today) and s["turn"]:
                    result["signals"].append({"code":code,"symbol":symbol,"name":str(q["名称"]),"yesterday_pct":yesterday,"today_pct":today,"observed_at":now().isoformat(),**s})
            except Exception as e:
                result["failed"]+=1
                result["errors"].append(code+": "+str(e)[:180])
                if any(x in str(e).lower() for x in ("429","rate limit","限流","too many requests")):
                    result["errors"].append("provider rate limit: stopped without retry")
                    break
            clock.sleep(.5)
        result["status"]="partial"  # snapshot freshness and full coverage not independently verified
        # Quote snapshot has no independently verified per-symbol timestamp; never claim complete coverage.
        result["complete"]=False
        result["unchecked"]=max(0,result["eligible"]-result["checked"])
        result["coverage_ratio"]=result["checked"]/result["universe"] if result["universe"] else 0
        result["resolved"]=result["evaluated"]+result.get("not_yesterday_down",0)
        result["unresolved"]=max(0,result["eligible"]-result["resolved"])
    except Exception as e:
        result["errors"].append(str(e)[:500])
    return result

if __name__=="__main__":
    replay=os.getenv("REPLAY","0")=="1"
    result=scan(replay=replay)
    result["finished"]=now().isoformat()
    p=Path("data");p.mkdir(exist_ok=True)
    name=("replay-" if replay else "")+result["started"].replace(":","-")+".json"
    (p/name).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (p/("replay_latest.json" if replay else "latest.json" if "cutoff" in result else "last_attempt.json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
