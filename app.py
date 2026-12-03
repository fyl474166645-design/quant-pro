import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title="猎手 QUANT PRO",page_icon="🎯",layout="centered")
st.title("猎手 QUANT PRO")
st.caption("V0.3.2 · 免费云端研究验证版 · 不执行真实交易")
st.markdown("""<style>
.stApp {background:#0b1421;color:#e9eff7}
.stApp [data-baseweb="tab"] {color:#c7d5e6 !important}
.stApp [data-baseweb="tab"][aria-selected="true"] {color:#e8b54f !important}
.stApp [data-baseweb="tab"] p,.stApp [role="tab"] span,.stApp [role="tab"] div {color:#c7d5e6 !important}
.stApp [role="tab"][aria-selected="true"] p,.stApp [role="tab"][aria-selected="true"] span,.stApp [role="tab"][aria-selected="true"] div {color:#e8b54f !important}
.qgrid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:8px 0}
.qtile {background:#162336;border:1px solid #2b4056;border-radius:12px;padding:12px;min-width:0}
.qlabel {font-size:13px;color:#c7d5e6}
.qvalue {font-size:clamp(20px,5vw,28px);font-weight:650;color:#e8b54f;line-height:1.35;margin-top:6px}
@media(max-width:600px){.block-container {padding-left:14px;padding-right:14px;padding-top:1.2rem}.stApp [data-baseweb="tab"] {padding-left:8px;padding-right:8px}}

.stApp [data-testid="stButton"] button,.stApp [data-testid="stDownloadButton"] button {background:#20364d !important;color:#f1f5fa !important;border:1px solid #536b83 !important}
.stApp [data-testid="stButton"] button p {color:#f1f5fa !important}
.stApp [data-testid="stCaptionContainer"] p {color:#aebed0 !important}
.stApp [data-testid="stMetricLabel"] p {color:#c7d5e6 !important}
.stApp h1 {font-size:clamp(1.6rem,6vw,2.5rem)}
.stApp [data-testid="stMarkdownContainer"] a {color:#8fc7ff}
.stApp [data-testid="stExpander"] summary {color:#e9eff7}

[data-testid="stHeader"] {background:#0b1421}
[data-testid="stMetric"] {background:#162336;border:1px solid #2b4056;border-radius:12px;padding:12px}
[data-testid="stMetricValue"] {color:#e8b54f}
[data-testid="stMetricLabel"],[data-testid="stCaptionContainer"] {color:#adbed0}
.stApp h1,.stApp h2,.stApp h3 {color:#e8b54f}
.block-container {max-width:860px;padding-top:2rem;padding-bottom:3rem}
</style>""",unsafe_allow_html=True)
BASE="https://raw.githubusercontent.com/fyl474166645-design/quant-pro/main/data/"
def load(name):
    try:
        response=requests.get(BASE+name,timeout=15,params={"t":int(datetime.now().timestamp())})
        response.raise_for_status()
        return response.json()
    except (requests.RequestException,ValueError):
        return None
if st.button("刷新数据",width="stretch"):
    st.rerun()
probe=load("probe.json")
live=load("latest.json")
snapshot=next((x for x in (probe or {}).get("checks",[]) if x.get("name")=="sina_market_snapshot"),{})
import html
tiles=[("最近行情快照",f"{snapshot['rows']:,} 只" if isinstance(snapshot.get("rows"),int) else "暂无"),("最近候选信号",len(live.get("signals",[])) if live else "暂无"),("单轮扫描上限","60 只"),("扫描状态","有记录" if live else "待生成")]
st.markdown('<div class="qgrid">'+''.join(f'<div class="qtile"><div class="qlabel">{html.escape(label)}</div><div class="qvalue">{html.escape(str(value))}</div></div>' for label,value in tiles)+'</div>',unsafe_allow_html=True)
st.caption("北京时间 14:30 / 14:40 / 14:50 计划扫描；免费调度可能延迟。")
st.caption("快照时间戳尚未独立核实；有限样本研究，不是全市场实时选股或投资建议。")
tab1,tab2,tab3,tab4=st.tabs(["尾盘信号","历史验证","次日表现","数据健康"])
def show_scan(d):
    if not d:
        st.info("尚无可读取的扫描记录。可切换历史验证或数据健康查看已有报告。")
        return
    st.write("扫描状态",d.get("status","未知"))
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
        st.dataframe(display,hide_index=True,width="stretch")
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
            st.dataframe(frame,hide_index=True,width="stretch")
            st.download_button("导出观察结果 CSV",frame.to_csv(index=False).encode("utf-8-sig"),"followup.csv","text/csv")
        else: st.info("本次没有可展示的观察记录。")
        with st.expander("异常"): st.write(d.get("errors",[]))
with tab4:
    d=load("probe.json")
    if d:
        st.write("检测时间",d.get("time"))
        st.dataframe(d.get("checks",[]),hide_index=True,width="stretch")
    else: st.info("尚无接口检测报告")
    st.markdown("[云端实际运行日志](https://github.com/fyl474166645-design/quant-pro/actions)")
