import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import time

st.set_page_config(page_title="Pro Trading Terminal v9.0", layout="centered")

st.title("⚡ Pro Trading Terminal (v9.0)")

# --- TOP BAR: LIVE NIFTY 50 & INDIA VIX ---
@st.cache_data(ttl=180)
def get_market_indices():
    data = {}
    for key, tk in {"NIFTY": "^NSEI", "VIX": "^INDIAVIX"}.items():
        try:
            df = yf.download(tk, period="5d", interval="1d", progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=['Close'])
            c, p = float(df['Close'].iloc[-1]), float(df['Close'].iloc[-2])
            chg = round(c - p, 2)
            pct = round((chg / p) * 100, 2)
            data[key] = (round(c, 2), chg, pct)
        except Exception:
            data[key] = (None, None, None)
    return data

mkt = get_market_indices()
m_col1, m_col2 = st.columns(2)
with m_col1:
    n_val, n_chg, n_pct = mkt["NIFTY"]
    if n_val:
        st.metric("🇮🇳 NIFTY 50", f"{n_val}", f"{n_chg} ({n_pct}%)")
with m_col2:
    v_val, v_chg, v_pct = mkt["VIX"]
    if v_val:
        v_note = "Normal" if v_val < 16 else "High Risk ⚠️"
        st.metric(f"🌡️ INDIA VIX ({v_note})", f"{v_val}", f"{v_chg} ({v_pct}%)", delta_color="inverse")

# Controls Bar
c1, c2, c3 = st.columns([1.1, 1.4, 1.3])
with c1:
    auto_ref = st.toggle("🔄 Auto (30s)", value=False)
with c2:
    tf = st.selectbox("Timeframe", ["15m (Intraday)", "1h (Swing)", "1d (Positional)"], label_visibility="collapsed")
with c3:
    budget = st.number_input("Budget ₹", min_value=500, value=10000, step=1000, label_visibility="collapsed")

default_stocks = (
    "RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, SBIN, BHARTIARTL, LT, BAJFINANCE, HCLTECH, "
    "SUZLON, ZOMATO, IRCTC, IREDA, RVNL, MAZDOCK, HAL, BEL, TRENT, TATAELXSI, "
    "KPITTECH, PERSISTENT, POLYCAB, DIXON, CDSL, BSE, ANGELONE, MCX, JIOFIN, ADANIPOWER, "
    "TATASTEEL, VEDL, HINDALCO, PFC, RECLTD, NHPC, SJVN, BHEL, SAIL, GAIL, "
    "M&M, MARUTI, TMPV, BAJAJ-AUTO, SUNPHARMA, CIPLA, DIVISLAB, TITAN, DMART, ITC"
)

if "my_list" not in st.session_state:
    st.session_state.my_list = default_stocks
if "res_df" not in st.session_state:
    st.session_state.res_df = pd.DataFrame()
if "idx_df" not in st.session_state:
    st.session_state.idx_df = pd.DataFrame()
if "candles" not in st.session_state:
    st.session_state.candles = {}

def run_pro_scan(symbols_str, timeframe):
    p_val, i_val = ("5d", "15m") if "15m" in timeframe else (("1mo", "60m") if "1h" in timeframe else ("4mo", "1d"))
    hold = "Aaj Intraday (3:15 PM tak)" if "15m" in timeframe else ("2-5 Din (Swing)" if "1h" in timeframe else "1-3 Hafte (Positional)")

    # 1. Index Options
    idx_rows = []
    for name, (tk, step) in {"NIFTY": ("^NSEI", 50), "BANKNIFTY": ("^NSEBANK", 100), "SENSEX": ("^BSESN", 100)}.items():
        try:
            d = yf.download(tk, period=p_val, interval=i_val, progress=False)
            if isinstance(d.columns, pd.MultiIndex):
                d.columns = d.columns.get_level_values(0)
            d = d.dropna(subset=['Close'])
            e9 = float(d['Close'].ewm(span=9, adjust=False).mean().iloc[-1])
            e21 = float(d['Close'].ewm(span=21, adjust=False).mean().iloc[-1])
            atr = float((d['High'] - d['Low']).rolling(14).mean().iloc[-1])
            cp = round(float(d['Close'].iloc[-1]), 1)
            atm = int(round(cp / step) * step)
            if e9 > e21:
                idx_rows.append({"Index": name, "Spot": cp, "Option": f"🟢 {atm} CE", "T1": round(cp+atr,1), "T2": round(cp+2*atr,1), "SL": round(cp-atr,1)})
            else:
                idx_rows.append({"Index": name, "Spot": cp, "Option": f"🔴 {atm} PE", "T1": round(cp-atr,1), "T2": round(cp-2*atr,1), "SL": round(cp+atr,1)})
        except Exception:
            pass

    # 2. Stocks Scan
    syms = list(dict.fromkeys([s.strip().upper() for s in symbols_str.split(",") if s.strip()]))
    tks = [s + ".NS" for s in syms]
    raw = yf.download(tks, period=p_val, interval=i_val, group_by="ticker", progress=False)
    stk_rows, candle_map = [], {}

    for s in syms:
        try:
            df = raw.copy() if len(tks) == 1 else raw[s + ".NS"].copy()
            df = df.dropna(subset=['Close'])
            if len(df) < 26:
                continue

            df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()

            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rsi = round(float((100 - (100 / (1 + (gain / loss)))).iloc[-1]), 1)

            avg_vol = float(df['Volume'].rolling(10).mean().iloc[-1])
            curr_vol = float(df['Volume'].iloc[-1])
            vol_ok = curr_vol > (1.15 * avg_vol)

            prev_h, prev_l, prev_c = float(df['High'].iloc[-2]), float(df['Low'].iloc[-2]), float(df['Close'].iloc[-2])
            pivot = (prev_h + prev_l + prev_c) / 3
            res1 = round((2 * pivot) - prev_l, 2)
            sup1 = round((2 * pivot) - prev_h, 2)

            macd = df['Close'].ewm(span=12, adjust=False).mean() - df['Close'].ewm(span=26, adjust=False).mean()
            msig = macd.ewm(span=9, adjust=False).mean()
            atr = float((df['High'] - df['Low']).rolling(14).mean().iloc[-1])
            cp = round(float(df['Close'].iloc[-1]), 2)
            if pd.isna(atr) or atr == 0:
                atr = cp * 0.015

            e9, e21 = float(df['EMA9'].iloc[-1]), float(df['EMA21'].iloc[-1])
            m_val, ms_val = float(macd.iloc[-1]), float(msig.iloc[-1])
            step = 50 if cp > 2000 else (20 if cp > 1000 else (10 if cp > 500 else 5))
            atm = int(round(cp / step) * step)

            checks = 0
            if e9 > e21: checks += 1
            if m_val > ms_val: checks += 1
            if 45 <= rsi <= 70: checks += 1
            if vol_ok: checks += 1
            if cp > pivot: checks += 1

            if e9 > e21 and m_val > ms_val:
                sig, opt, strong = "🟢 STRONG BUY", f"BUY {atm} CE", True
                t1, t2, t3, sl = round(cp+atr,2), round(cp+2*atr,2), round(cp+3*atr,2), round(cp-1.2*atr,2)
            elif e9 > e21:
                sig, opt, strong = "🟢 BUY", f"BUY {atm} CE", False
                t1, t2, t3, sl = round(cp+0.8*atr,2), round(cp+1.6*atr,2), round(cp+2.4*atr,2), round(cp-1.2*atr,2)
            elif e9 < e21 and m_val < ms_val:
                sig, opt, strong = "🔴 STRONG SELL", f"BUY {atm} PE", True
                t1, t2, t3, sl = round(cp-atr,2), round(cp-2*atr,2), round(cp-3*atr,2), round(cp+1.2*atr,2)
            else:
                sig, opt, strong = "🔴 SELL", f"BUY {atm} PE", False
                t1, t2, t3, sl = round(cp-0.8*atr,2), round(cp-1.6*atr,2), round(cp-2.4*atr,2), round(cp+1.2*atr,2)

            stk_rows.append({
                "Stock": s, "Signal": sig, "Stars": checks, "Score": f"{checks}/5 ⭐",
                "Price": f"₹{cp}", "Option": opt, "T1": f"₹{t1}", "T2": f"₹{t2}", "T3": f"₹{t3}",
                "SL": f"₹{sl}", "Support": f"₹{sup1}", "Resistance": f"₹{res1}", "RSI": rsi,
                "Volume": "High 🔥" if vol_ok else "Normal", "Hold": hold,
                "RawCP": cp, "RawT1": t1, "RawSL": sl, "Strong": strong
            })
            candle_map[s] = df[['Open', 'High', 'Low', 'Close', 'EMA9', 'EMA21']].tail(35)
        except Exception:
            pass

    return pd.DataFrame(idx_rows), pd.DataFrame(stk_rows), candle_map

if st.button("⚡ SCAN LIVE MARKET NOW", type="primary", use_container_width=True) or auto_ref:
    with st.spinner("Candles, VIX, Support/Resistance aur Top Picks scan ho rahe hain..."):
        i_df, s_df, c_map = run_pro_scan(st.session_state.my_list, tf)
        st.session_state.idx_df = i_df
        st.session_state.res_df = s_df
        st.session_state.candles = c_map

tab1, tab2, tab3 = st.tabs(["🏆 Top Picks & Signals", "🕯️ Candlestick & Plan", "⚙️ 40-50 Shares Box"])

with tab1:
    if not st.session_state.idx_df.empty:
        st.caption("🇮🇳 INDEX OPTIONS (NIFTY / BANKNIFTY / SENSEX)")
        st.dataframe(st.session_state.idx_df, hide_index=True, use_container_width=True)

    if not st.session_state.res_df.empty:
        df = st.session_state.res_df
        # Top 3 Best Picks Highlight
        top_picks = df[df["Signal"].str.contains("BUY")].sort_values(by="Stars", ascending=False).head(3)
        if not top_picks.empty:
            st.subheader("🏆 Aaj Ke Top 3 Best Buy Picks")
            cols = st.columns(len(top_picks))
            for idx_col, (_, r_top) in zip(cols, top_picks.iterrows()):
                idx_col.success(f"**{r_top['Stock']}**\n\n{r_top['Price']} ({r_top['Score']})\n\n🎯 T1: {r_top['T1']}")

        only_best = st.toggle("Sirf STRONG Signals Dikhayein", value=True)
        show_df = df[df["Strong"] == True] if only_best else df
        st.caption(f"📋 FULL LIST ({len(show_df)} Shares)")
        st.dataframe(show_df[["Stock", "Signal", "Score", "Price", "Option", "T1", "SL"]], hide_index=True, use_container_width=True)
    else:
        st.info("Upar 'SCAN LIVE MARKET NOW' button dabayein.")

with tab2:
    if not st.session_state.res_df.empty:
        df = st.session_state.res_df
        pick = st.selectbox("Share Chunein (Candlestick & Full Report):", df["Stock"].tolist())
        r = df[df["Stock"] == pick].iloc[0]

        st.markdown(f"### {r['Stock']} — {r['Signal']} ({r['Score']})")
        st.write(f"**Option:** `{r['Option']}` | **⏳ Hold:** {r['Hold']} | [📰 Latest News Dekhein](https://google.com{r['Stock']}+share+news+today)")

        c_a, c_b, c_c = st.columns(3)
        c_a.metric("Spot Price", r["Price"])
        c_b.metric("RSI (Strength)", r["RSI"])
