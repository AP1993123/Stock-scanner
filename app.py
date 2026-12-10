import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="7-in-1 Pro Stock Scanner", layout="centered")

st.title("🚀 7-in-1 Pro Stock Scanner")
st.write("Apne pasand ka scanner chunein, live graph aur Target/Stop-Loss dekhein.")

# 7 Scanners ka Menu
scanner_choice = st.selectbox(
    "🔍 Apna Scanner Chunein (1 se 7):",
    [
        "1. All-in-One Pro Scanner (Overall Trend)",
        "2. Intraday Volume Breakout (Aaj Ki Tezi)",
        "3. EMA Crossover Scanner (Naya Trend)",
        "4. RSI Oversold Scanner (Saste/Gire Hue Shares)",
        "5. Strong Uptrend Scanner (50-Day Support)",
        "6. Overbought Alert (Profit Booking / Girawat)",
        "7. Single Stock Quick Search (Koi Bhi 1 Share)"
    ]
)

default_50_stocks = (
    "RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, SBIN, BHARTIARTL, LICI, ITC, HINDUNILVR, "
    "LT, BAJFINANCE, HCLTECH, MARUTI, SUNPHARMA, ADANIENT, KOTAKBANK, TITAN, ONGC, AXISBANK, "
    "NTPC, ULTRACEMCO, ADANIPORTS, WIPRO, COALINDIA, POWERGRID, M&M, BAJAJFINSV, NESTLEIND, JSWSTEEL, "
    "TATASTEEL, GRASIM, TECHM, HINDALCO, DRREDDY, CIPLA, SBILIFE, HDFCLIFE, BRITANNIA, APOLLOHOSP, "
    "EICHERMOT, DIVISLAB, BAJAJ-AUTO, HEROMOTOCO, INDUSINDBK, BPCL, SHRIRAMFIN, TRENT, BEL, HAL"
)

if "7. Single Stock" in scanner_choice:
    single_sym = st.text_input("Kisi bhi 1 NSE Share ka naam likhein (jaise ZOMATO, SUZLON, IRCTC):", "RELIANCE")
    user_input = single_sym
else:
    user_input = st.text_area("Stocks ki list (Comma lagakar - 50+ likh sakte hain):", default_50_stocks, height=100)

if "scan_data" not in st.session_state:
    st.session_state.scan_data = None
if "raw_history" not in st.session_state:
    st.session_state.raw_history = {}

def run_7_scanners(symbols_list, mode):
    clean_symbols = list(dict.fromkeys([s.strip().upper() for s in symbols_list if s.strip()]))
    tickers = [s + ".NS" for s in clean_symbols]
    
    raw_data = yf.download(tickers, period="4mo", interval="1d", group_by="ticker", progress=False)
    results = []
    history_dict = {}
    
    for sym in clean_symbols:
        ticker = sym + ".NS"
        try:
            df = raw_data.copy() if len(tickers) == 1 else raw_data[ticker].copy()
            df = df.dropna(subset=['Close'])
            
            if df.empty or len(df) < 30:
                continue

            # Indicators Calculation
            df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()
            df['SMA_50'] = df['Close'].rolling(window=50).mean()

            # RSI (14)
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))

            # MACD
            ema12 = df['Close'].ewm(span=12, adjust=False).mean()
            ema26 = df['Close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = ema12 - ema26
            df['MACD_Sig'] = df['MACD'].ewm(span=9, adjust=False).mean()

            # Volume & ATR
            df['Avg_Vol'] = df['Volume'].rolling(window=10).mean()
            high_low = df['High'] - df['Low']
            high_close = (df['High'] - df['Close'].shift()).abs()
            low_close = (df['Low'] - df['Close'].shift()).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            df['ATR'] = tr.rolling(window=14).mean()

            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            price = round(float(latest['Close']), 2)
            ema9 = float(latest['EMA_9'])
            ema21 = float(latest['EMA_21'])
            sma50 = float(latest['SMA_50']) if pd.notna(latest['SMA_50']) else ema21
            rsi = round(float(latest['RSI']), 1)
            macd = float(latest['MACD'])
            macd_sig = float(latest['MACD_Sig'])
            vol_spike = bool(latest['Volume'] > (1.2 * latest['Avg_Vol']))
            atr = float(latest['ATR']) if pd.notna(latest['ATR']) else (price * 0.02)

            # Default Target & Stop-Loss
            sl_buy = round(price - (1.5 * atr), 2)
            tgt_buy = round(price + (3.0 * atr), 2)
            sl_sell = round(price + (1.5 * atr), 2)
            tgt_sell = round(price - (3.0 * atr), 2)

            signal = None
            future_view = ""
            final_tgt = tgt_buy
            final_sl = sl_buy

            # 7 Scanners Logic
            if "1. All-in-One" in mode or "7. Single Stock" in mode:
                if ema9 > ema21 and macd > macd_sig:
                    signal = "🟢 STRONG BUY"
                    future_view = "Tezi ke sanket (Upar ja sakta hai)"
                elif ema9 > ema21:
                    signal = "🟢 BUY"
                    future_view = "Trend positive hai"
                else:
                    signal = "🔴 SELL / WEAK"
                    future_view = "Kamzori (Niche ja sakta hai)"
                    final_tgt, final_sl = tgt_sell, sl_sell

            elif "2. Intraday Volume" in mode:
                if vol_spike and price > float(prev['Close']):
                    signal = "🟢 VOL BREAKOUT"
                    future_view = "Badi kharidari ke saath tezi"
                elif vol_spike and price < float(prev['Close']):
                    signal = "🔴 VOL SELLOFF"
                    future_view = "Badi bikwali ke saath girawat"
                    final_tgt, final_sl = tgt_sell, sl_sell

            elif "3. EMA Crossover" in mode:
                if float(prev['EMA_9']) <= float(prev['EMA_21']) and ema9 > ema21:
                    signal = "🟢 FRESH BUY CROSS"
                    future_view = "Abhi naya up-trend shuru hua hai"
                elif float(prev['EMA_9']) >= float(prev['EMA_21']) and ema9 < ema21:
                    signal = "🔴 FRESH SELL CROSS"
                    future_view = "Abhi naya down-trend shuru hua hai"
                    final_tgt, final_sl = tgt_sell, sl_sell

            elif "4. RSI Oversold" in mode:
                if rsi <= 38:
                    signal = "🟢 OVERSOLD BUY"
                    future_view = "Bahut gir chuka hai, bounce aa sakta hai"

            elif "5. Strong Uptrend" in mode:
                if price > sma50 and ema9 > ema21 and rsi > 50:
                    signal = "🟢 SUPER UPTREND"
                    future_view = "50-Day support ke upar majboot tezi"

            elif "6. Overbought Alert" in mode:
                if rsi >= 70:
                    signal = "🔴 OVERBOUGHT"
                    future_view = "Bahut badh chuka hai, profit booking ka risk"
                    final_tgt, final_sl = tgt_sell, sl_sell

            if signal:
                results.append({
                    "Stock": sym,
                    "Signal": signal,
                    "Price": f"₹{price}",
                    "Target": f"₹{final_tgt}",
                    "StopLoss": f"₹{final_sl}",
                    "RSI": rsi,
                    "FutureView": future_view
                })
                history_dict[sym] = df[['Close', 'EMA_9', 'EMA_21']].tail(45)
                
        except Exception:
            pass
            
    return pd.DataFrame(results), history_dict

if st.button("🚀 Run Selected Scanner", use_container_width=True):
    stock_list = [s for s in user_input.split(",") if s.strip()]
    with st.spinner("Scanner chal raha hai..."):
        df_res, hist = run_7_scanners(stock_list, scanner_choice)
        st.session_state.scan_data = df_res
        st.session_state.raw_history = hist

if st.session_state.scan_data is not None:
    df_res = st.session_state.scan_data
    
    if df_res.empty:
        st.warning("Is scanner ki sharton par abhi koi share match nahi hua. Doosra scanner try karein!")
    else:
        st.success(f"Total {len(df_res)} Shares Mile Hain!")

        # Live Graph & Trade Plan Section
        st.subheader("📊 Live Graph & Trade Plan")
        selected_stock = st.selectbox("Share chunein:", df_res["Stock"].tolist())
        
        if selected_stock and selected_stock in st.session_state.raw_history:
            row = df_res[df_res["Stock"] == selected_stock].iloc[0]
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Current Price", row["Price"])
            c2.metric("🎯 Target", row["Target"])
            c3.metric("🛑 Stop-Loss", row["StopLoss"])
            
            st.info(f"**Signal:** {row['Signal']} | **RSI:** {row['RSI']} | **Andaza:** {row['FutureView']}")
            
            st.line_chart(st.session_state.raw_history[selected_stock], use_container_width=True)

        st.divider()
        st.subheader("📋 Scanner Result Table")
        st.table(df_res[["Stock", "Signal", "Price", "Target", "StopLoss"]])
