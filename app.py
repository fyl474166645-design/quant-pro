import streamlit as st
import requests
st.set_page_config(page_title="猎手 QUANT PRO",page_icon="🎯",layout="centered")
st.title("猎手 QUANT PRO")
st.caption("V0.1 免费行情验证 · 非实盘交易")
url="https://raw.githubusercontent.com/fyl474166645-design/quant-pro/main/data/latest.json"
try:
    r=requests.get(url,timeout=15,headers={"Cache-Control":"no-cache"})
    r.raise_for_status()
    d=r.json()
except Exception:
    st.info("尚无可读取的真实扫描记录。请查看 GitHub Actions 执行状态。")
    st.stop()
st.write("采集开始（北京时间）",d["started"])
st.write("信号截止",d.get("cutoff","未计算"))
st.warning("有限覆盖验证，不保证全市场或实时；历史结果不是当前信号。")
a,b=st.columns(2)
a.metric("行情快照股票数",d["universe"])
b.metric("已检查",d["checked"])
a.metric("分钟数据已验证",d["minute_checked"])
b.metric("候选信号",len(d["signals"]))
st.write("运行状态",d["status"])
if d["signals"]: st.dataframe(d["signals"],use_container_width=True,hide_index=True)
else: st.info("本次没有记录到候选信号；不代表全市场无信号。")
with st.expander("异常和缺失"):
    st.write(d["errors"])
st.caption("来源："+d["source"])
