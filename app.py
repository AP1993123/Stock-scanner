import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="Pro Trading Terminal v6.1", layout="centered")

st.title("📊 Pro Trading Terminal (v6.1)")
st.write("🟢 = Upar Jayega (BUY/CALL)  |  🔴 = Niche Jayega (SELL/PUT)")

# 3 Main Tabs
tab1, tab2, tab3 = st.tabs(["📈 Stocks (1D to 1Yr)", "⚡ Options (Call/Put)", "🔮 Futures Buy/Sell"])

# ==========================================
# TAB 1: STOCKS (INTRADAY, SWING, LONG TERM)
# ==========================================
with tab1:
    st.subheader("📈 Stocks Buy/Sell Planner")
    
    timeframe_choice = st.selectbox(
        "⏳ Samay Chunein:",
        [
            "Intraday (Aaj Kharid Kar Aaj Bechna - 1 Day)",
            "Short Term / Swing (3 se 7 Din)",
            "Medium Term (1 se 6 Mahine)",
            "Long Term Investment (1 Saal ya Zyada)"
        ]
    )
    
    default_stocks = "BEL, RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, SBIN, HAL, TATASTEEL, ADANIENT, BAJFINANCE, NTPC, LT, MARUTI, SUNPHARMA"
    stock_input = st.text_area("Stocks ke naam likhein (Comma lagakar):", default_stocks, height=80)
    
    if st.button("🔍 Scan Stocks Now", use_container_width=True):
        symbols = list(dict.fromkeys([s.strip().upper() for s in stock_input.split(",") if s.strip()]))
        tickers = [s + ".NS" for s in symbols]
        
        if "Intraday" in timeframe_choice:
            period_val, mult_tgt, mult_sl = "1mo", 1.2, 0.8
        elif "Short Term" in timeframe_choice:
            period_val, mult_tgt, mult_sl = "3mo", 2.5, 1.2
        elif "Medium Term" in timeframe_choice:
            period_val, mult_tgt, mult_sl = "1y", 6.0, 2.5
        else:
            period_val, mult_tgt, mult_sl = "2y", 12.0, 4.0

        with st.spinner("Live signals nikal rahe hain..."):
            raw = yf.download(tickers, period=period_val, interval="1d", group_by="ticker", progress=False)
            stock_plans = []
            
            for sym in symbols:
                t = sym + ".NS"
                try:
                    df = raw.copy() if len(tickers) == 1 else raw[t].copy()
                    df = df.dropna(subset=['Close'])
                    if len(df) < 20:
                        continue
                        
                    df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
                    df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()
                    
                    high_low = df['High'] - df['Low']
                    high_close = (df['High'] - df['Close'].shift()).abs()
                    low_close = (df['Low'] - df['Close'].shift()).abs()
                    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
                    atr = float(tr.rolling(window=14).mean().iloc[-1])
                    
                    price = round(float(df['Close'].iloc[-1]), 1)
                    ema9 = float(df['EMA_9'].iloc[-1])
                    ema21 = float(df['EMA_21'].iloc[-1])
                    
                    if pd.isna(atr):
                        atr = price * 0.02

                    if ema9 >= ema21:
                        signal_icon = "🟢 BUY"
                        tgt1 = round(price + (atr * mult_tgt * 0.6), 1)
                        tgt2 = round(price + (atr * mult_tgt), 1)
                        sl = round(price - (atr * mult_sl), 1)
                    else:
                        signal_icon = "🔴 SELL"
                        tgt1 = round(price - (atr * mult_tgt * 0.6), 1)
                        tgt2 = round(price - (atr * mult_tgt), 1)
                        sl = round(price + (atr * mult_sl), 1)

                    stock_plans.append({
                        "Stock": sym,
                        "Signal": signal_icon,
                        "Price": f"₹{price}",
                        "Target": f"₹{tgt1} - ₹{tgt2}",
                        "StopLoss": f"₹{sl}"
                    })
                except Exception:
                    pass
                    
            if stock_plans:
                df_out = pd.DataFrame(stock_plans)
                green_cnt = len(df_out[df_out["Signal"] == "🟢 BUY"])
                red_cnt = len(df_out[df_out["Signal"] == "🔴 SELL"])
                
                st.success(f"🟢 GREEN (BUY): {green_cnt}  |  🔴 RED (SELL): {red_cnt}")
                st.table(df_out)

# ==========================================
# TAB 2: OPTIONS TRADING (NIFTY / BANKNIFTY / SENSEX)
# ==========================================
with tab2:
    st.subheader("⚡ Options Trading (Call / Put)")
    
    index_choice = st.selectbox("Index Chunein:", ["NIFTY 50", "BANK NIFTY", "SENSEX"])
    index_map = {
        "NIFTY 50": ("^NSEI", 50),
        "BANK NIFTY": ("^NSEBANK", 100),
        "SENSEX": ("^BSESN", 100)
    }
    
    idx_ticker, step = index_map[index_choice]
    
    if st.button("📡 Check Option Signal Now", use_container_width=True):
        with st.spinner(f"{index_choice} check ho raha hai..."):
            idx_df = yf.download(idx_ticker, period="1mo", interval="1d", progress=False)
            if isinstance(idx_df.columns, pd.MultiIndex):
                idx_df.columns = idx_df.columns.get_level_values(0)
            idx_df = idx_df.dropna(subset=['Close'])
            
            spot = round(float(idx_df['Close'].iloc[-1]), 2)
            ema9 = float(idx_df['Close'].ewm(span=9, adjust=False).mean().iloc[-1])
            ema21 = float(idx_df['Close'].ewm(span=21, adjust=False).mean().iloc[-1])
            atm_strike = round(spot / step) * step
            
            st.metric(f"{index_choice} Current Price", f"{spot}")
            
            if ema9 >= ema21:
                st.success(f"## 🟢 GREEN SIGNAL: CALL (CE) KHARIDEIN")
                st.write(f"**Option Name:** **{index_choice} {atm_strike} CALL (CE)**")
                st.write(f"**Index Target:** {round(spot + (step*3), 0)} | **Stop-Loss:** {round(spot - (step*2), 0)}")
            else:
                st.error(f"## 🔴 RED SIGNAL: PUT (PE) KHARIDEIN")
                st.write(f"**Option Name:** **{index_choice} {atm_strike} PUT (PE)**")
                st.write(f"**Index Target:** {round(spot - (step*3), 0)} | **Stop-Loss:** {round(spot + (step*2), 0)}")

    st.divider()
    st.subheader("🧮 Option Target Calculator")
    opt_price = st.number_input("Broker app mein Option ka Buy Price likhein (Jaise 78):", min_value=1.0, value=78.0, step=1.0)
    
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Buy", f"₹{opt_price}")
    c2.metric("🟢 Target 1", f"₹{round(opt_price * 1.15, 1)}")
    c3.metric("🟢 Target 2", f"₹{round(opt_price * 1.35, 1)}")
    c4.metric("🔴 StopLoss", f"₹{round(opt_price * 0.80, 1)}")

# ==========================================
# TAB 3: FUTURES BUY / SELL
# ==========================================
with tab3:
    st.subheader("🔮 Futures Buy / Sell Scanner")
    fut_choice = st.selectbox("Future Chunein:", ["NIFTY FUT", "BANKNIFTY FUT", "RELIANCE FUT", "BEL FUT", "HDFCBANK FUT", "SBIN FUT", "TATASTEEL FUT"])
    
    fut_map = {
        "NIFTY FUT": "^NSEI",
        "BANKNIFTY FUT": "^NSEBANK",
        "RELIANCE FUT": "RELIANCE.NS",
        "BEL FUT": "BEL.NS",
        "HDFCBANK FUT": "HDFCBANK.NS",
        "SBIN FUT": "SBIN.NS",
        "TATASTEEL FUT": "TATASTEEL.NS"
    }
    
    if st.button("📈 Check Future Signal", use_container_width=True):
        f_tick = fut_map[fut_choice]
        fdf = yf.download(f_tick, period="2mo", interval="1d", progress=False)
        if isinstance(fdf.columns, pd.MultiIndex):
            fdf.columns = fdf.columns.get_level_values(0)
        fdf = fdf.dropna(subset=['Close'])
        
        f_price = round(float(fdf['Close'].iloc[-1]), 1)
        f_ema9 = float(fdf['Close'].ewm(span=9, adjust=False).mean().iloc[-1])
        f_ema21 = float(fdf['Close'].ewm(span=21, adjust=False).mean().iloc[-1])
        
        if f_ema9 >= f_ema21:
            st.success(f"## 🟢 GREEN: {fut_choice} BUY (LONG)")
            st.write(f"**Buy Price:** ₹{f_price} | **🟢 Target:** ₹{round(f_price * 1.025, 1)} | **🔴 Stop-Loss:** ₹{round(f_price * 0.988, 1)}")
        else:
            st.error(f"## 🔴 RED: {fut_choice} SELL (SHORT)")
            st.write(f"**Sell Price:** ₹{f_price} | **🟢 Target:** ₹{round(f_price * 0.975, 1)} | **🔴 Stop-Loss:** ₹{round(f_price * 1.012, 1)}")

