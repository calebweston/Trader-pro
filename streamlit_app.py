import streamlit as st, yfinance as yf, pandas as pd, numpy as np

st.set_page_config(page_title="Mini Trader (Lite)", layout="wide")
tickers = st.sidebar.text_input("Tickers", "AAPL, MSFT, NVDA")
T = [t.strip().upper() for t in tickers.split(",") if t.strip()]
start = st.sidebar.text_input("Start date", "2018-01-01")
eq = st.sidebar.number_input("Account ($)", 10000.0, step=100.0)
st.title("Mini Trader (Lite)"); st.caption("Education only")

@st.cache_data
def px(T, start):
    if not T: return pd.DataFrame()
    d = yf.download(T, start=start, progress=False, group_by="column")
    if len(T)==1: adj = d["Adj Close"].to_frame(T[0]) if "Adj Close" in d else d["Close"].to_frame(T[0])
    else: adj = d["Adj Close"] if "Adj Close" in d.columns.get_level_values(0) else d["Close"]
    return adj.dropna(how="all").ffill().bfill()

def suggest(last, w, eq):
    rows=[]
    for s, wt in w.items():
        p=float(last.get(s, np.nan))
        if not np.isfinite(p): continue
        qty=int(abs(wt*eq)//p); 
        if qty>0: rows.append(dict(symbol=s, side=("buy" if wt>0 else "sell"), qty=qty, price=round(p,2), weight=round(wt,3)))
    return pd.DataFrame(rows)

prices = px(T, start)
if prices.empty: st.info("Add tickers in the sidebar.")
else:
    last = prices.iloc[-1].astype(float)
    if len(prices.columns)==1:
        s = prices.columns[0]; series = prices[s].dropna()
        sma50 = series.rolling(50).mean(); sma200 = series.rolling(200).mean()
        long = sma50.iloc[-1] > sma200.iloc[-1]
        st.subheader(s + (" — LONG" if long else " — CASH"))
        st.line_chart(pd.DataFrame({"Price":series, "SMA50":sma50, "SMA200":sma200}))
        w = pd.Series({s: 0.10 if long else 0.0})
    else:
        rets = prices.pct_change().fillna(0.0)
        z = (rets.sub(rets.mean(axis=1), axis=0) - rets.rolling(20).mean())/(rets.rolling(20).std()+1e-8)
        a = -z.shift(1).iloc[-1].dropna()
        k=max(2,int(len(a)*0.2)); top=a.abs().nlargest(k).index
        w = (a[top]/a[top].abs().sum()).clip(-0.1,0.1)
        st.dataframe(w.rename("weight"))
    orders = suggest(last, w, eq)
    st.markdown("**Suggested orders**"); st.dataframe(orders) if not orders.empty else st.info("No orders today.")
