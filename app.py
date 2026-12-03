import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title="猎手 QUANT PRO",page_icon="🎯",layout="centered")
st.title("猎手 QUANT PRO")
st.caption("V0.2 · 免费云端研究验证版 · 不执行真实交易")
BASE="https://raw.githubusercontent.com/fyl474166645-design/quant-pro/main/data/"
def load(name):
    try:
        response=requests.get(BASE+name,timeout=15,params={"t":int(datetime.now().timestamp())})
        response.raise_for_status()
        return response.json()
    except (requests.RequestException,ValueError):
        return None
if st.button("刷新数据",use_container_width=True):
    st.rerun()
st.warning("有限样本验证；行情快照时间戳尚未独立核实。不是实时全市场选股或投资建议。")
tab1,tab2,tab3,tab4=st.tabs(["尾盘信号","历史验证","次日表现","数据健康"])
def show_scan(d):
    if not d:
        st.info("尚无可读取的扫描记录")
        return
    st.write("扫描状态",d.get("status","未知"))
    st.caption("实际采集："+str(d.get("started","未知"))+"；信号截止："+str(d.get("cutoff","未计算")))
    a,b=st.columns(2)
    a.metric("行情快照股票数",d.get("universe",0))
    b.metric("实际检查",d.get("checked",0))
    a.metric("分钟计算成功",d.get("minute_checked",0))
    b.metric("候选信号",len(d.get("signals",[])))
    if d.get("signals"):
        frame=pd.DataFrame(d["signals"])
        st.dataframe(frame,hide_index=True,use_container_width=True)
        st.download_button("导出当前信号 CSV",frame.to_csv(index=False).encode("utf-8-sig"),"signals.csv","text/csv")
    else:
        st.info("本次未记录到候选信号，不代表全市场无信号。")
    with st.expander("数据异常与抽样范围"):
        st.write(d.get("errors",[]))
        st.write(d.get("sample_symbols",[]))
with tab1:
    d=load("latest.json")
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
            st.dataframe(frame,hide_index=True,use_container_width=True)
            st.download_button("导出观察结果 CSV",frame.to_csv(index=False).encode("utf-8-sig"),"followup.csv","text/csv")
        else: st.info("本次没有可展示的观察记录。")
        with st.expander("异常"): st.write(d.get("errors",[]))
with tab4:
    d=load("probe.json")
    if d:
        st.write("检测时间",d.get("time"))
        st.dataframe(d.get("checks",[]),hide_index=True,use_container_width=True)
    else: st.info("尚无接口检测报告")
    st.markdown("[云端实际运行日志](https://github.com/fyl474166645-design/quant-pro/actions)")
