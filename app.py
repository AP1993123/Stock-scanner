import streamlit as st
import yfinance as yf
import pandas as pd
import time

st.set_page_config(page_title="Pro Options & Stock Terminal v6.0", layout="centered")

st.title("⚡ Pro Stock & Options Terminal (v6.0)")

col_ref1, col_ref2 = st.columns([2, 1])
with col_ref1:
    auto_refresh = st.toggle("🔄 Live Auto-Refresh (Har 30 Sec)", value=False)
with col_ref2:
    tf_choice = st.selectbox("⏱️ Timeframe:", ["15 Minutes (Intraday)", "1 Hour (Short Term)", "1 Day (Swing)"])

st.subheader("🇮🇳 Live Index Options (NIFTY / BANKNIFTY / SENSEX)")

def analyze_index_options(timeframe):
    indices = {
        "NIFTY 50": ("^NSEI", 50),
        "BANK NIFTY": ("^NSEBANK", 100),
        "SENSEX": ("^BSESN", 100)
    }
    p_val, i_val = ("5d", "15m") if "15 Minutes" in timeframe else (("1mo", "60m") if "1 Hour" in timeframe else ("3mo", "1d"))
    idx_results = []

    for name, (ticker, step) in indices.items():
        try:
            df = yf.download(ticker, period=p_val, interval=i_val, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=['Close'])
            if len(df) < 21:
                continue

            df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()

            high_low = df['High'] - df['Low']
            high_close = (df['High'] - df['Close'].shift()).abs()
            low_close = (df['Low'] - df['Close'].shift()).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            atr = float(tr.rolling(window=14).mean().iloc[-1])

            curr = round(float(df['Close'].iloc[-1]), 2)
            ema9 = float(df['EMA_9'].iloc[-1])
            ema21 = float(df['EMA_21'].iloc[-1])
            atm_strike = int(round(curr / step) * step)

            if ema9 > ema21:
                opt_type = f"🟢 BUY {atm_strike} CE (CALL)"
                t1 = round(curr + (0.8 * atr), 1)
                t2 = round(curr + (1.5 * atr), 1)
                t3 = round(curr + (2.2 * atr), 1)
                sl = round(curr - (1.0 * atr), 1)
            else:
                opt_type = f"🔴 BUY {atm_strike} PE (PUT)"
                t1 = round(curr - (0.8 * atr), 1)
                t2 = round(curr - (1.5 * atr), 1)
                t3 = round(curr - (2.2 * atr), 1)
                sl = round(curr + (1.0 * atr), 1)

            idx_results.append({
                "Index": name,
                "Spot": curr,
                "Option Signal": opt_type,
                "T1": t1,
                "T2": t2,
                "T3": t3,
                "StopLoss": sl
            })
        except Exception:
            pass
    return pd.DataFrame(idx_results)

idx_df = analyze_index_options(tf_choice)
if not idx_df.empty:
    st.table(idx_df)

st.divider()

st.subheader("📋 Apne 40-50 Shares Likhein (Small / Mid / Large Cap)")

default_mix_stocks = (
    "RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, SBIN, BHARTIARTL, LT, BAJFINANCE, HCLTECH, "
    "SUZLON, ZOMATO, IRCTC, IREDA, RVNL, MAZDOCK, HAL, BEL, TRENT, TATAELXSI, "
    "KPITTECH, PERSISTENT, POLYCAB, DIXON, CDSL, BSE, ANGELONE, MCX, JIOFIN, ADANIPOWER, "
    "TATASTEEL, VEDL, HINDALCO, PFC, RECLTD, NHPC, SJVN, BHEL, SAIL, GAIL, "
    "M&M, MARUTI, TMPV, BAJAJ-AUTO, SUNPHARMA, CIPLA, DIVISLAB, TITAN, DMART, ITC"
)

col_btn1, col_btn2 = st.columns(2)
if "stock_box_text" not in st.session_state:
    st.session_state.stock_box_text = default_mix_stocks

with col_btn1:
    if st.button("🗑️ Box Khali Karein (Clear)", use_container_width=True):
        st.session_state.stock_box_text = ""
        st.rerun()
with col_btn2:
    if st.button("🔄 Default 50 Shares Bharein", use_container_width=True):
        st.session_state.stock_box_text = default_mix_stocks
        st.rerun()

user_input = st.text_area(
    "Koi bhi NSE Share likhein (Comma lagakar - 40 se 50+ shares):",
    value=st.session_state.stock_box_text,
    height=120
)
st.session_state.stock_box_text = user_input

only_strong = st.checkbox("🎯 Sirf Strong Signals (BUY / CALL / PUT) hi dikhayein", value=False)

if "scan_data" not in st.session_state:
    st.session_state.scan_data = None
if "raw_history" not in st.session_state:
    st.session_state.raw_history = {}

def scan_stocks_and_options(symbols_list, timeframe):
    clean_symbols = list(dict.fromkeys([s.strip().upper() for s in symbols_list if s.strip()]))
    tickers = [s + ".NS" for s in clean_symbols]

    p_val, i_val = ("5d", "15m") if "15 Minutes" in timeframe else (("1mo", "60m") if "1 Hour" in timeframe else ("4mo", "1d"))
    raw_data = yf.download(tickers, period=p_val, interval=i_val, group_by="ticker", progress=False)

    results = []
    history_dict = {}

    if "15 Minutes" in timeframe:
        hold_time = "Aaj Intraday (3:15 PM tak)"
    elif "1 Hour" in timeframe:
        hold_time = "2 se 5 Din (Short Swing)"
    else:
        hold_time = "1 se 3 Hafte (Positional)"

    for sym in clean_symbols:
        ticker = sym + ".NS"
        try:
            df = raw_data.copy() if len(tickers) == 1 else raw_data[ticker].copy()
            df = df.dropna(subset=['Close'])
            if df.empty or len(df) < 26:
                continue

            df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()

            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))

            ema12 = df['Close'].ewm(span=12, adjust=False).mean()
            ema26 = df['Close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = ema12 - ema26
            df['MACD_Sig'] = df['MACD'].ewm(span=9, adjust=False).mean()

            high_low = df['High'] - df['Low']
            high_close = (df['High'] - df['Close'].shift()).abs()
            low_close = (df['Low'] - df['Close'].shift()).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            atr = float(tr.rolling(window=14).mean().iloc[-1])

            price = round(float(df['Close'].iloc[-1]), 2)
            ema9 = float(df['EMA_9'].iloc[-1])
            ema21 = float(df['EMA_21'].iloc[-1])
            rsi = round(float(df['RSI'].iloc[-1]), 1)
            macd = float(df['MACD'].iloc[-1])
            macd_sig = float(df['MACD_Sig'].iloc[-1])

            if pd.isna(atr) or atr == 0:
                atr = price * 0.015

            step = 50 if price > 2000 else (20 if price > 1000 else (10 if price > 500 else 5))
            atm_strike = int(round(price / step) * step)

            if ema9 > ema21 and macd > macd_sig:
                sig = "🟢 STRONG BUY"
                opt_rec = f"BUY {atm_strike} CE (CALL)"
                t1 = round(price + (1.0 * atr), 2)
                t2 = round(price + (2.0 * atr), 2)
                t3 = round(price + (3.0 * atr), 2)
                sl = round(price - (1.2 * atr), 2)
            elif ema9 > ema21:
                sig = "🟢 BUY"
                opt_rec = f"BUY {atm_strike} CE (CALL)"
                t1 = round(price + (0.8 * atr), 2)
                t2 = round(price + (1.6 * atr), 2)
                t3 = round(price + (2.5 * atr), 2)
                sl = round(price - (1.2 * atr), 2)
            elif ema9 < ema21 and macd < macd_sig:
                sig = "🔴 STRONG SELL"
                opt_rec = f"BUY {atm_strike} PE (PUT)"
                t1 = round(price - (1.0 * atr), 2)
                t2 = round(price - (2.0 * atr), 2)
                t3 = round(price - (3.0 * atr), 2)
                sl = round(price + (1.2 * atr), 2)
            else:
                sig = "🔴 SELL / WEAK"
                opt_rec = f"BUY {atm_strike} PE (PUT)"
                t1 = round(price - (0.8 * atr), 2)
                t2 = round(price - (1.6 * atr), 2)
                t3 = round(price - (2.5 * atr), 2)
                sl = round(price + (1.2 * atr), 2)

            results.append({
                "Stock": sym,
                "Signal": sig,
                "Price": f"₹{price}",
                "Option Trade": opt_rec,
                "T1": f"₹{t1}",
                "T2": f"₹{t2}",
                "T3": f"₹{t3}",
                "StopLoss": f"₹{sl}",
                "Hold Time": hold_time,
                "RSI": rsi
            })
            history_dict[sym] = df[['Close', 'EMA_9', 'EMA_21']].tail(45)
        except Exception:
            pass

    return pd.DataFrame(results), history_dict

if st.button("🚀 Scan All Shares & Options Now", use_container_width=True) or auto_refresh:
    stock_list = [s for s in user_input.split(",") if s.strip()]
    with st.spinner("Live Candles, Call/Put Strikes aur 3 Targets scan ho rahe hain..."):
        df_res, hist = scan_stocks_and_options(stock_list, tf_choice)
        st.session_state.scan_data = df_res
        st.session_state.raw_history = hist

if st.session_state.scan_data is not None and not st.session_state.scan_data.empty:
    df_res = st.session_state.scan_data.copy()
    if only_strong:
        df_res = df_res[df_res["Signal"].str.contains("STRONG")]

    if not df_res.empty:
        st.success(f"Scan Complete! Total {len(df_res)} Shares Ready")

        st.subheader("📊 Share Chunein (3 Targets, Holding Time & Graph)")
        sel_stock = st.selectbox("Dropdown se share select karein:", df_res["Stock"].tolist())

        if sel_stock and sel_stock in st.session_state.raw_history:
            r = df_res[df_res["Stock"] == sel_stock].iloc[0]

            st.info(f"**{r['Stock']}** | **Signal:** {r['Signal']} | **Option:** `{r['Option Trade']}` | **⏳ Kitna Samay Rakhein:** {r['Hold Time']}")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Spot Price", r["Price"])
