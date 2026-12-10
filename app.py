import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import ta
from datetime import datetime
import json
import os

st.set_page_config(page_title="SMC Pro Gold 2.0", page_icon="👑", layout="wide")

# ==========================================
# 1. CSS (Warm Sunset Theme)
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap');
    * { font-family: 'Cairo', sans-serif; }
    .stApp { background: linear-gradient(135deg, #FF9A00 0%, #FFD700 100%); color: #000000; }
    [data-testid="stSidebar"] { background-color: rgba(255, 255, 255, 0.85); border-right: 2px solid #D4AF37; }
    [data-testid="stSidebar"] * { color: #000000 !important; }
    .glass-card {
        background: #ffffff; border-radius: 20px; padding: 30px;
        border: 4px solid #D4AF37; box-shadow: 0 15px 40px rgba(0, 0, 0, 0.2);
        text-align: center; position: relative; max-width: 600px; margin: auto;
    }
    .buy-signal { color: #008000; font-size: 70px; font-weight: 900; margin: 0; line-height: 1.1;}
    .sell-signal { color: #FF0000; font-size: 70px; font-weight: 900; margin: 0; line-height: 1.1;}
    .wait-signal { color: #D35400; font-size: 60px; font-weight: 900; margin: 0; }
    .info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-top: 25px; }
    .info-item { background: #FFF8E7; border-radius: 12px; padding: 15px; border-left: 5px solid #D4AF37; box-shadow: inset 0 0 5px rgba(0,0,0,0.05); }
    .info-title { font-size: 14px; color: #555; margin-bottom: 5px; text-transform: uppercase; font-weight: bold; }
    .info-value { font-size: 24px; font-weight: 900; font-family: monospace; }
    .val-black { color: #000000; }
    .val-red { color: #FF0000; }
    .val-blue { color: #0056b3; }
    .progress-container { width: 100%; background: #e0e0e0; border-radius: 10px; height: 10px; margin: 20px 0; overflow: hidden; }
    .progress-bar { height: 100%; border-radius: 10px; transition: width 0.5s; }
    .fib-badge { background: #D4AF37; color: white; padding: 5px 15px; border-radius: 20px; font-size: 13px; font-weight: bold; display: inline-block; margin-bottom: 10px; box-shadow: 0 4px 10px rgba(212, 175, 55, 0.4); }
    div.stButton > button:first-child {
        background: #ffffff !important; color: #D35400 !important; border: 2px solid #D35400 !important; 
        border-radius: 12px !important; font-weight: 900 !important; font-size: 18px !important; padding: 15px 30px !important;
        transition: all 0.3s ease !important; width: 100%; box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1) !important;
    }
    div.stButton > button:first-child:hover { background: #D35400 !important; color: #ffffff !important; transform: translateY(-3px); box-shadow: 0 8px 25px rgba(211, 84, 0, 0.4) !important; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. Memory
# ==========================================
MEMORY_FILE = "trade_memory_web.json"
def save_memory(trade):
    with open(MEMORY_FILE, "w") as f:
        json.dump({"trade": trade}, f)

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"trade": None}

memory = load_memory()
if 'active_trade' not in st.session_state:
    st.session_state.active_trade = memory['trade']

# ==========================================
# 3. Settings
# ==========================================
st.sidebar.title("⚙️ SMC Pro Gold 2.0 (Web)")
timeframe = st.sidebar.selectbox("الفريم", ["5m", "15m", "1h"], index=0)
mode = st.sidebar.radio("الاستراتيجية:", ["5 Trades/Day (سريع)", "Sniper Mode (قناص)"], index=0)

if st.sidebar.button("🔄 مسح الصفقة الحالية", use_container_width=True):
    st.session_state.active_trade = None
    save_memory(st.session_state.active_trade)
    st.rerun()

@st.cache_data(ttl=60)
def get_data(ticker, interval):
    data = yf.download(tickers=ticker, period="30d", interval=interval, progress=False)
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    return data.dropna()

# ==========================================
# 4. Logic
# ==========================================
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    if st.button(f"🚀 فحص السوق الآن (Scan XAUUSD)", use_container_width=True):
        with st.spinner('جاري تحليل السيولة والهيكل...'):
            try:
                df = get_data("GC=F", timeframe)
                live_price = float(df['Close'].iloc[-1])
                
                if st.session_state.active_trade is not None:
                    trade = st.session_state.active_trade
                    # Note: For web, we just clear it after some time or manual clear since we don't have live price to check SL/TP hits accurately.
                    # Keeping it simple: user clears it manually or after a while.
                    pass
                
                if st.session_state.active_trade is None:
                    df['EMA200'] = ta.trend.ema_indicator(df['Close'], window=200)
                    df['EMA50'] = ta.trend.ema_indicator(df['Close'], window=50)
                    df['RSI'] = ta.momentum.rsi(df['Close'], window=14)
                    
                    last = df.iloc[-1]
                    prev = df.iloc[-2]
                    prev2 = df.iloc[-3]
                    
                    fvg_bull = last['Low'] > prev2['High']
                    fvg_bear = last['High'] < prev2['Low']
                    ob_bull = (prev['Close'] < prev['Open']) and (last['Close'] > last['Open']) and (last['Close'] > prev['High'])
                    ob_bear = (prev['Close'] > prev['Open']) and (last['Close'] < last['Open']) and (last['Close'] < prev['Low'])
                    
                    required_score = 50 if "5 Trades" in mode else 70
                    max_sl_dist = 30.0 
                    min_dist = 10.0 

                    trend_buy = (last['EMA50'] > last['EMA200']) and (last['Close'] > last['EMA50']) and (last['RSI'] > 50)
                    trend_sell = (last['EMA50'] < last['EMA200']) and (last['Close'] < last['EMA50']) and (last['RSI'] < 50)

                    swing_high = df['High'].rolling(window=50).max().iloc[-1]
                    swing_low = df['Low'].rolling(window=50).min().iloc[-1]
                    diff = swing_high - swing_low
                    
                    in_fib_buy_zone = False
                    in_fib_sell_zone = False
                    
                    if diff > 0:
                        in_fib_buy_zone = (live_price <= (swing_high - (diff * 0.5))) and (live_price >= (swing_high - (diff * 0.786)))
                        in_fib_sell_zone = (live_price >= (swing_low + (diff * 0.5))) and (live_price <= (swing_low + (diff * 0.786)))

                    if trend_buy:
                        score = 45 
                        if last['RSI'] > 50: score += 10
                        if fvg_bull: score += 20
                        if ob_bull: score += 20
                        if in_fib_buy_zone: score += 15 
                        
                        if score >= required_score:
                            recent_low = df['Low'].rolling(20).min().iloc[-1]
                            sl_dist = live_price - (recent_low - 0.5)
                            sl = live_price - max_sl_dist if (sl_dist > max_sl_dist or sl_dist <= 0) else recent_low - 0.5
                            
                            past_highs = sorted([h for h in df['High'].iloc[-100:].values if h >= live_price + min_dist])
                            tp1 = past_highs[0] if len(past_highs) > 0 else live_price + min_dist
                            tp2_candidates = [h for h in past_highs if h >= tp1 + 5.0]
                            tp2 = tp2_candidates[0] if len(tp2_candidates) > 0 else tp1 + 5.0
                            tp3_candidates = [h for h in past_highs if h >= tp2 + 5.0]
                            tp3 = tp3_candidates[0] if len(tp3_candidates) > 0 else tp2 + 5.0

                            st.session_state.active_trade = {
                                'type': 'BUY', 'score': min(score, 99), 'entry': live_price, 
                                'sl_dist': abs(live_price - sl), 'tp1_dist': abs(tp1 - live_price), 'tp2_dist': abs(tp2 - live_price), 'tp3_dist': abs(tp3 - live_price), 
                                'time': datetime.now().strftime("%H:%M"), 'fib': in_fib_buy_zone
                            }
                            save_memory(st.session_state.active_trade)
                            
                    elif trend_sell:
                        score = 45 
                        if last['RSI'] < 50: score += 10
                        if fvg_bear: score += 20
                        if ob_bear: score += 20
                        if in_fib_sell_zone: score += 15 
                        
                        if score >= required_score:
                            recent_high = df['High'].rolling(20).max().iloc[-1]
                            sl_dist = (recent_high + 0.5) - live_price
                            sl = live_price + max_sl_dist if (sl_dist > max_sl_dist or sl_dist <= 0) else recent_high + 0.5
                            
                            past_lows = sorted([l for l in df['Low'].iloc[-100:].values if l <= live_price - min_dist], reverse=True)
                            tp1 = past_lows[0] if len(past_lows) > 0 else live_price - min_dist
                            tp2_candidates = [l for l in past_lows if l <= tp1 - 5.0]
                            tp2 = tp2_candidates[0] if len(tp2_candidates) > 0 else tp1 - 5.0
                            tp3_candidates = [l for l in past_lows if l <= tp2 - 5.0]
                            tp3 = tp3_candidates[0] if len(tp3_candidates) > 0 else tp2 - 5.0

                            st.session_state.active_trade = {
                                'type': 'SELL', 'score': min(score, 99), 'entry': live_price, 
                                'sl_dist': abs(sl - live_price), 'tp1_dist': abs(live_price - tp1), 'tp2_dist': abs(live_price - tp2), 'tp3_dist': abs(live_price - tp3), 
                                'time': datetime.now().strftime("%H:%M"), 'fib': in_fib_sell_zone
                            }
                            save_memory(st.session_state.active_trade)

                if st.session_state.active_trade is not None:
                    t = st.session_state.active_trade
                    is_buy = t['type'] == "BUY"
                    sig_class = "buy-signal" if is_buy else "sell-signal"
                    color_hex = "#008000" if is_buy else "#FF0000"
                    icon = "📈 BUY" if is_buy else "📉 SELL"
                    
                    conf_color = "#FF0000" if t['score'] < 50 else "#008000"
                    fib_html = '<div class="fib-badge">✨ Fibonacci Zone Active (+15%)</div>' if t.get('fib') else ''
                    
                    # تحويل المسافات إلى نقاط (1 دولار فالدهب = 10 نقاط)
                    sl_pips = int(t['sl_dist'] * 10)
                    tp1_pips = int(t['tp1_dist'] * 10)
                    tp2_pips = int(t['tp2_dist'] * 10)
                    tp3_pips = int(t['tp3_dist'] * 10)

                    html = f"""<div class="glass-card">
<div style="display:flex; justify-content:space-between; color:#666; font-size:14px; margin-bottom:10px; font-weight:bold;">
<span>👑 SMC PRO GOLD 2.0 ({t['time']})</span>
<span style="color:{color_hex};">● ACTIVE</span>
</div>
{fib_html}
<h1 class="{sig_class}">{icon}</h1>
<div class="progress-container"><div class="progress-bar" style="width: {t['score']}%; background: {conf_color};"></div></div>
<div style="text-align:right; color:{conf_color}; font-weight:900; font-size:20px;">{t['score']}% Confidence</div>

<div style="background-color:#fff3cd; color:#856404; padding:10px; border-radius:10px; margin-top:15px; font-size:14px; font-weight:bold;">
⚠️ قم بتطبيق هذه المسافات على السعر الحالي في MT5
</div>

<div class="info-grid">
<div class="info-item" style="grid-column: span 2; border-left-color: #000000;">
<div class="info-title">Direction / الاتجاه</div>
<div class="info-value val-black">{t['type']} at Market</div>
</div>
<div class="info-item" style="border-left-color: #FF0000;">
<div class="info-title">🔴 Stop Loss Distance</div>
<div class="info-value val-red">{sl_pips} Pips</div>
</div>
<div class="info-item" style="border-left-color: #0056b3;">
<div class="info-title">💰 Target 1 Distance</div>
<div class="info-value val-blue">{tp1_pips} Pips</div>
</div>
<div class="info-item" style="border-left-color: #0056b3;">
<div class="info-title">💰 Target 2 Distance</div>
<div class="info-value val-blue">{tp2_pips} Pips</div>
</div>
<div class="info-item" style="border-left-color: #0056b3;">
<div class="info-title">💰 Target 3 Distance</div>
<div class="info-value val-blue">{tp3_pips} Pips</div>
</div>
</div>
<div style="margin-top:20px; font-size:14px; color:#555; border-top:1px solid #ddd; padding-top:15px; display:flex; justify-content:space-between; font-weight:bold;">
<span>Web Price (Delayed): <b style="color:#000;">${live_price:.2f}</b></span><span>Mode: <b style="color:#D35400;">{mode}</b></span>
</div></div>"""
                    st.markdown(html, unsafe_allow_html=True)
                else:
                    html_wait = """<div class="glass-card" style="border-color: #D35400;">
<h1 class="wait-signal">⏳ WAITING</h1>
<p style="color:#555; font-size:18px; font-weight:bold;">البوت كينتظر توافق المتوسطات مع الهيكل (SMC).</p>
<p style="color:#888; font-size:14px;">جرب تكليكي على فحص السوق من جديد.</p>
</div>"""
                    st.markdown(html_wait, unsafe_allow_html=True)

            except Exception as e:
                st.error(f"وقع خطأ: {e}")
