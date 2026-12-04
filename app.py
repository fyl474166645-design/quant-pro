import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title="猎手 QUANT PRO",page_icon="🎯",layout="centered")
import html
import json
from pathlib import Path

st.markdown("""<style>
.stApp {background:#171418;color:#e9eff7}
.stApp [data-baseweb="tab"] {color:#c7d5e6 !important}
.stApp [data-baseweb="tab"][aria-selected="true"] {color:#f05260 !important}
.stApp [data-baseweb="tab"] p,.stApp [role="tab"] span,.stApp [role="tab"] div {color:#c7d5e6 !important}
.stApp [role="tab"][aria-selected="true"] p,.stApp [role="tab"][aria-selected="true"] span,.stApp [role="tab"][aria-selected="true"] div {color:#f05260 !important}
.qgrid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:8px 0}
.qtile {background:#262025;border:1px solid #49343d;border-radius:12px;padding:12px;min-width:0}
.qlabel {font-size:13px;color:#c7d5e6}
.qvalue {font-size:clamp(20px,5vw,28px);font-weight:650;color:#f05260;line-height:1.35;margin-top:6px}
@media(max-width:600px){.block-container {padding-left:14px;padding-right:14px;padding-top:1.2rem}.stApp [data-baseweb="tab"] {padding-left:8px;padding-right:8px}}

.stApp [data-testid="stButton"] button,.stApp [data-testid="stDownloadButton"] button {background:#40232c !important;color:#f1f5fa !important;border:1px solid #536b83 !important}
.stApp [data-testid="stButton"] button p {color:#f1f5fa !important}
.stApp [data-testid="stCaptionContainer"] p {color:#aebed0 !important}
.stApp [data-testid="stMetricLabel"] p {color:#c7d5e6 !important}
.stApp h1 {font-size:clamp(1.6rem,6vw,2.5rem)}
.stApp [data-testid="stMarkdownContainer"] a {color:#8fc7ff}
.stApp [data-testid="stExpander"] summary {color:#e9eff7}

[data-testid="stHeader"] {background:#171418}
[data-testid="stMetric"] {background:#262025;border:1px solid #49343d;border-radius:12px;padding:12px}
[data-testid="stMetricValue"] {color:#f05260}
[data-testid="stMetricLabel"],[data-testid="stCaptionContainer"] {color:#adbed0}
.stApp h1,.stApp h2,.stApp h3 {color:#f05260}
.block-container {max-width:860px;padding-top:2rem;padding-bottom:3rem}
/* Compact research terminal, mobile-first */
.block-container {max-width:1050px;padding-top:1.5rem}
[data-testid="stVerticalBlock"] {gap:.75rem}
.qbrand {display:flex;align-items:center;gap:12px;padding:8px 0 14px;border-bottom:1px solid #49343d}
.qmark {display:grid;place-items:center;width:38px;height:38px;border:1px solid #b63342;border-radius:9px;color:#f05260;font-size:24px}
.qname {font-size:21px;font-weight:750;letter-spacing:.03em;color:#edf3fb}
.qsub {font-size:11px;letter-spacing:.12em;color:#aabbd0;margin-top:4px}
.qtag {margin-left:auto;font-size:10px;color:#b9c7da;border:1px solid #40506a;padding:4px 7px;border-radius:4px;white-space:nowrap}
.qgrid {gap:0;background:#211c21;border:1px solid #49343d;border-radius:9px;overflow:hidden;margin:4px 0}
.qtile {border:0;border-radius:0;background:transparent;padding:12px 14px}
.qtile:nth-child(odd) {border-right:1px solid #49343d}
.qtile:nth-child(-n+2) {border-bottom:1px solid #49343d}
.qlabel {font-size:12px;color:#aebfd2}
.qvalue {font-size:23px;color:#e9eff7;font-variant-numeric:tabular-nums;margin-top:4px}
.qtile:nth-child(2) .qvalue {color:#f05260}
.qsection {font-size:13px;letter-spacing:.08em;color:#aebfd2;margin:8px 0 2px}
.qstatus {background:#211c21;border:1px solid #49343d;border-left:3px solid #f05260;border-radius:6px;padding:13px 14px}
.qstatus strong {font-size:16px;color:#edf3fb}
.qstatus p {font-size:12px;line-height:1.6;color:#b0c0d4;margin:6px 0 0}
.qschedule {display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0}
.qslot {border:1px solid #49343d;border-radius:6px;padding:9px;text-align:center;background:#211c21}
.qslot b {font-size:17px;color:#dce8f7;display:block;font-variant-numeric:tabular-nums}
.qslot span {font-size:10px;color:#aebfd2}
.stApp [data-testid="stButton"] button {background:#40232c !important;border-color:#75404a !important;min-height:36px}
.stApp [data-testid="stButton"] button p {font-size:13px}
.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stCaptionContainer"] p {color:#aebfd2 !important}
.stApp h2,.stApp h3 {color:#e9eff7}
@media(max-width:600px){.block-container {padding-top:1.2rem}.qbrand {gap:9px}.qname {font-size:19px}.qtag {font-size:9px}}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="qbrand"><div class="qmark">◎</div><div><div class="qname">猎手 QUANT PRO</div><div class="qsub">A股量化研究终端 · V0.3.6</div></div><div class="qtag">研究版</div></div>',unsafe_allow_html=True)
BASE="https://raw.githubusercontent.com/fyl474166645-design/quant-pro/main/data/"
def load(name):
    # Prefer the latest published report; local checkout is only a fallback.
    try:
        response=requests.get(BASE+name,timeout=5,params={"t":int(datetime.now().timestamp())})
        response.raise_for_status()
        value=response.json()
        if isinstance(value,dict):
            return value
    except (requests.RequestException,ValueError):
        pass
    try:
        local=Path(__file__).resolve().parent / "data" / name
        value=json.loads(local.read_text(encoding="utf-8"))
        if isinstance(value,dict):
            st.caption("远程报告暂不可读取，显示部署时保存的本地报告："+name)
            return value
    except (OSError,ValueError):
        pass
    return None
probe=load("probe.json")
live=load("latest.json")
snapshot=next((x for x in (probe or {}).get("checks",[]) if x.get("name")=="sina_market_snapshot"),{})
today=datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()
is_today=bool(live and str(live.get("cutoff","")).startswith(today))
tiles=[("最近行情快照",f"{snapshot['rows']:,}" if isinstance(snapshot.get("rows"),int) else "—"),("本日最近候选",len(live.get("signals",[])) if is_today else "—"),("本轮实际检查",live.get("checked","—") if is_today else "—"),("本轮候选覆盖",f"{live.get('checked',0)/live['eligible']:.1%}" if is_today and live.get("eligible") else "—")]
st.markdown('<div class="qsection">市场概览 / MARKET OVERVIEW</div><div class="qgrid">'+''.join(f'<div class="qtile"><div class="qlabel">{html.escape(label)}</div><div class="qvalue">{html.escape(str(value))}</div></div>' for label,value in tiles)+'</div>',unsafe_allow_html=True)
if st.button("刷新报告",use_container_width=True):
    st.rerun()
tab1,tab2,tab3,tab4=st.tabs(["尾盘选股","历史验证","次日跟踪","数据中心"])
def show_scan(d):
    if not d:
        st.info("尚无可读取的扫描记录。可切换历史验证或数据健康查看已有报告。")
        return
    st.write("扫描状态",d.get("status","未知"))
    if not d.get("snapshot_timestamp_verified"):
        st.warning("行情快照时间未经独立验证；不可视为完整实时全市场结果。")
    if d.get("universe"):
        st.caption(f"全市场检查覆盖率 {d.get('checked',0)/d['universe']:.2%}；异常 {len(d.get('errors',[]))} 项")
    st.caption("实际采集："+str(d.get("started","未知"))+"；信号截止："+str(d.get("cutoff","未计算")))
    a,b=st.columns(2)
    a.metric("行情快照股票数",d.get("universe",0))
    b.metric("实际检查",d.get("checked",0))
    a.metric("分钟计算成功",d.get("minute_checked",0))
    b.metric("候选信号",len(d.get("signals",[])))
    if d.get("eligible"):
        ratio=min(1,d.get("checked",0)/d["eligible"])
        st.progress(ratio,text=f"本轮候选检查覆盖 {ratio:.1%}（非全市场覆盖）")
    st.caption(f"日线有效 {d.get('daily_valid','未记录')} · 完整规则计算 {d.get('evaluated','未记录')} · 未检查 {d.get('unchecked','未记录')}")
    if d.get("signals"):
        frame=pd.DataFrame(d["signals"])
        display=frame.drop(columns=["series"],errors="ignore").rename(columns={"code":"代码","name":"名称","today_pct":"当日涨幅%","yesterday_pct":"昨日涨幅%","close":"信号参考价","observed_at":"观察时间"})
        st.dataframe(display,hide_index=True,use_container_width=True)
        choices={str(i):s for i,s in enumerate(d["signals"])}
        key=st.selectbox("查看个股信号依据",list(choices),format_func=lambda k: choices[k]["name"]+" "+choices[k]["code"],key="detail_"+str(d.get("mode","legacy")))
        item=choices[key]
        st.write("MA5：",item.get("ma_previous2"),"→",item.get("ma_previous"),"→",item.get("ma_now"))
        if item.get("series"):
            points=pd.DataFrame(item["series"])
            points["time"]=pd.to_datetime(points["time"]).dt.strftime("%H:%M")
            st.line_chart(points.set_index("time")[["close","ma5"]])
        st.download_button("导出当前信号 CSV",display.to_csv(index=False).encode("utf-8-sig"),"signals.csv","text/csv")
    else:
        st.info("本次未记录到候选信号，不代表全市场无信号。")
    with st.expander("数据异常与抽样范围"):
        st.write(d.get("errors",[]))
        st.write(d.get("sample_symbols",[]))
with tab1:
    d=live
    if d and not str(d.get("cutoff","")).startswith(datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()):
        st.warning("显示的是历史扫描记录，不是今日信号。")
    if not d:
        st.markdown('<div class="qstatus"><strong>尚无尾盘扫描报告</strong><p>系统按北京时间计划运行。报告尚未生成不等于没有候选股票。</p></div><div class="qsection">计划扫描节点 / 北京时间</div><div class="qschedule">'+''.join(f'<div class="qslot"><b>{t}</b><span>计划执行</span></div>' for t in ("14:30","14:40","14:50"))+'</div>',unsafe_allow_html=True)
    else:
        show_scan(d)
    last=load("last_attempt.json")
    if last: st.caption("最近非有效扫描窗口记录："+str(last.get("started"))+" / "+str(last.get("status")))
with tab2:
    st.caption("历史样本使用当前股票名单，仅用于数据链路验证，不是无偏历史回测。")
    show_scan(load("replay_latest.json"))
with tab3:
    st.caption("相对于信号参考价格的观察涨跌幅，未模拟成交、手续费、复权及滑点。")
    d=load("followup_latest.json")
    if not d:
        st.info("尚无次日观察报告")
    else:
        st.write("观察时间",d.get("time"))
        st.write("状态",d.get("status"))
        rows=[]
        for item in d.get("rows",[]):
            row={k:item.get(k) for k in ("symbol","name","signal_cutoff","observed_at","reference_price","date")}
            for t in ("09:45","10:00","10:30","11:30"):
                value=item.get(t)
                row[t+"价格"]=value["price"] if value else None
                row[t+"参考涨跌幅%"]=value["gross_reference_pct"] if value else None
            rows.append(row)
        if rows:
            frame=pd.DataFrame(rows)
            st.dataframe(frame,hide_index=True,use_container_width=True)
            st.download_button("导出观察结果 CSV",frame.to_csv(index=False).encode("utf-8-sig"),"followup.csv","text/csv")
        else: st.info("本次没有可展示的观察记录。")
        with st.expander("异常"): st.write(d.get("errors",[]))
with tab4:
    d=probe
    if d:
        st.write("检测时间",d.get("time"))
        st.dataframe(d.get("checks",[]),hide_index=True,use_container_width=True)
    else: st.info("尚无接口检测报告")
    st.markdown("[云端实际运行日志](https://github.com/fyl474166645-design/quant-pro/actions)")

st.caption("研究用途 · 不执行真实交易。行情快照时间未独立核实，免费调度可能延迟；当前为有限样本，不是全市场实时选股。")
