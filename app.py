import streamlit as st
import pandas as pd
import yfinance as yf

st.set_page_config(page_title="NSE Stock Scanner", layout="wide")
st.title("NSE Stock Scanner")

DEFAULT_50 = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY",
    "HINDUNILVR", "ITC", "SBIN", "BHARTIARTL", "KOTAKBANK",
    "LT", "AXISBANK", "ASIANPAINT", "MARUTI", "SUNPHARMA",
    "TITAN", "BAJFINANCE", "ULTRACEMCO", "NESTLEIND", "WIPRO",
    "HCLTECH", "NTPC", "POWERGRID", "M&M", "TATAMOTORS",
    "ADANIENT", "ADANIPORTS", "JSWSTEEL", "TATASTEEL", "COALINDIA",
    "BAJAJFINSV", "GRASIM", "TECHM", "HINDALCO", "ONGC",
    "CIPLA", "DRREDDY", "EICHERMOT", "DIVISLAB", "APOLLOHOSP",
    "HEROMOTOCO", "BRITANNIA", "INDUSINDBK", "BPCL", "TATACONSUM",
    "SBILIFE", "HDFCLIFE", "BAJAJ-AUTO", "SHRIRAMFIN", "TRENT",
]

raw_text = st.text_area(
    "शेयर के नाम लिखें (comma या नई लाइन से अलग करें)",
    value=", ".join(DEFAULT_50),
    height=180,
)

symbols = [
    s.strip().upper().replace(".NS", "")
    for s in raw_text.replace("\n", ",").split(",")
    if s.strip()
]
symbols = list(dict.fromkeys(symbols))

st.caption(f"बॉक्स में कुल शेयर: {len(symbols)}")
if len(symbols) < 50:
    st.warning("कम से कम 50 शेयर लिखें।")

def calc_rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, pd.NA)
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return round(float(val), 2) if pd.notna(val) else None

if st.button("Scan Market Now", use_container_width=True):
    tickers = [f"{s}.NS" for s in symbols]
    with st.spinner(f"{len(symbols)} शेयर स्कैन हो रहे हैं..."):
        data = yf.download(
            tickers,
            period="3mo",
            interval="1d",
            group_by="ticker",
            threads=True,
            progress=False,
        )

    rows = []
    for sym, tkr in zip(symbols, tickers):
        try:
            df = data[tkr] if isinstance(data.columns, pd.MultiIndex) else data
            df = df.dropna(subset=["Close"])
            if len(df) < 20:
                continue

            price = round(float(df["Close"].iloc[-1]), 2)
            rsi = calc_rsi(df["Close"])
            avg_vol = float(df["Volume"].iloc[-21:-1].mean())
            high_vol = "Yes" if float(df["Volume"].iloc[-1]) > 1.5 * avg_vol else "No"

            if rsi is not None and rsi <= 35:
                signal = "BUY WATCH"
            elif rsi is not None and rsi >= 70:
                signal = "OVERBOUGHT"
            else:
                signal = "WAIT"

            rows.append({
                "Stock": sym,
                "Price (₹)": price,
                "RSI": rsi,
                "High Vol": high_vol,
                "Signal": signal,
            })
        except Exception:
            rows.append({
                "Stock": sym,
                "Price (₹)": None,
                "RSI": None,
                "High Vol": "-",
                "Signal": "ERROR",
            })

    st.success(f"Scan Complete! ({len(rows)} शेयर)")
    res_df = pd.DataFrame(rows)
    res_df.index = range(1, len(res_df) + 1)
    st.dataframe(res_df, use_container_width=True, height=900)
