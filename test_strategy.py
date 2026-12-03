import pandas as pd
import pytest
from strategy import signal,first_red

def test_first_red():
    assert first_red(-1,1)
    assert not first_red(0,1)
    assert not first_red(-1,0)

def test_turn_and_future():
    day=pd.Timestamp("2026-12-03").date()
    t=pd.date_range("2026-12-03 09:35","2026-12-03 11:30",freq="5min").append(pd.date_range("2026-12-03 13:05","2026-12-03 15:00",freq="5min"))
    b=pd.DataFrame({"时间":t,"收盘":10.0})
    cutoff=pd.Timestamp("2026-12-03 14:30")
    closes=[10,9,8,7,6,5,10]
    ends=pd.date_range("2026-12-03 13:30",cutoff,freq="10min")
    for x,y in zip(ends,closes): b.loc[b["时间"]==x,"收盘"]=y
    a=signal(b,day,cutoff)
    assert a["turn"]
    assert a["ma_previous2"]==8
    assert a["ma_previous"]==7
    assert a["ma_now"]==7.2
    b.loc[b["时间"]>cutoff,"收盘"]=999
    assert signal(b,day,cutoff)==a
    with pytest.raises(ValueError): signal(b.drop(index=0),day,cutoff)
