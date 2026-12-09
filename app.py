import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="My Stock Scanner", layout="centered")

st.title("📈 Live NSE Stock Scanner")
st.write("EMA + RSI + Volume par aadharit live signal check karein.")

default_stocks = "RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, SBIN, TATAMOTORS, ADANIENT, BAJFINANCE"
user_input = st.text_area("Stocks ke naam likhein (Comma lagakar):", default_stocks)

def analyze_stock(symbol):
    ticker = symbol.strip().upper() + ".NS"
    df = yf.download(ticker, period="1mo", interval="1d", progress=False)
    
    if df.empty or len(df) < 21:
        return None

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()

    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    df['Avg_Vol'] = df['Volume'].rolling(window=10).mean()

    latest = df.iloc[-1]
    price = round(float(latest['Close']), 2)
    ema9 = float(latest['EMA_9'])
    ema21 = float(latest['EMA_21'])
    rsi = round(float(latest['RSI']), 2)
    vol_spike = bool(latest['Volume'] > (1.2 * latest['Avg_Vol']))

    signal = "⏳ WAIT"
    if ema9 > ema21 and 55 <= rsi <= 70 and vol_spike:
        signal = "🟢 STRONG BUY"
    elif ema9 < ema21 and 30 <= rsi <= 45 and vol_spike:
        signal = "🔴 STRONG SELL"

    return {
        "Stock": symbol.strip().upper(),
        "Price (₹)": price,
        "RSI": rsi,
        "High Vol": "Yes" if vol_spike else "No",
        "Signal": signal
    }

if st.button("🔍 Scan Market Now", use_container_width=True):
    stock_list = [s for s in user_input.split(",") if s.strip()]
    results = []
    
    with st.spinner("Live data scan ho raha hai..."):
        for s in stock_list:
            data = analyze_stock(s)
            if data:
                results.append(data)
                
    if results:
        st.success("Scan Complete!")
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
    else:
        st.error("Data nahi mil paya. Stock ka naam check karein.")
