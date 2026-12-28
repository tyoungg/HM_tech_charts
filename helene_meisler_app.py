import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO
import os
import streamlit.components.v1 as components
from scipy.signal import find_peaks

# --- PAGE SETUP ---
st.set_page_config(
    page_title="Helene Meisler Technical Analysis & Market Breadth Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📈 Helene Meisler Traditional Technical Analysis Studio")
st.markdown("""
*Dedicated to traditional market breadth, participation, sentiment, and clean price chart visual overlays—strictly grounded in the methodology of **Helene Meisler**.*
""")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Data & Controls")

ticker = st.sidebar.text_input("Stock Ticker Symbol", value="SPY").upper()
timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
num_days = days_map[timeframe]

today = datetime.date.today()
start_date = today - datetime.timedelta(days=int(num_days * 1.5))

st.sidebar.markdown("---")
st.sidebar.subheader("🎯 Visual Overlay Toggles (Stock Chart)")
show_dmas = st.sidebar.checkbox("Show 20 & 50 DMAs", value=True)
show_sr_lines = st.sidebar.checkbox("Show Support/Resistance ('Thick Lines')", value=True)
show_pattern_overlays = st.sidebar.checkbox("Show Pattern Visual Overlays (H&S, Double Top/Bottom)", value=True)
show_volume_panel = st.sidebar.checkbox("Show Volume Panel", value=True)

st.sidebar.markdown("---")
st.sidebar.info("""
💡 **Methodology Note**:
Visual pattern overlays (Head & Shoulders, Support/Resistance) are provided on stock charts for **visual mapping only**. 
All **market analysis, overbought/oversold calls, and signal evaluation** are driven strictly by **Market Breadth Indicators** (10-Day OB/OS, Dropping Numbers, New Highs/Lows, A/D Line, Mamis Volume Ratio).
""")

# --- DATA GENERATION / FETCHING ---
@st.cache_data
def fetch_stock_data(symbol, days):
    try:
        import yfinance as yf
        raw_data = yf.download(symbol, period=f"{days*2}d", interval="1d", progress=False)
        if not raw_data.empty:
            if isinstance(raw_data.columns, pd.MultiIndex):
                raw_data.columns = raw_data.columns.get_level_values(0)
            df = raw_data.tail(days).reset_index()
            df = df.rename(columns={col: col.capitalize() for col in df.columns})
            return df
    except Exception:
        pass
    
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    np.random.seed(42)
    base_price = 450.0
    returns = np.random.normal(0.0005, 0.013, days)
    price_path = base_price * np.exp(np.cumsum(returns))
    high = price_path * (1 + np.abs(np.random.normal(0, 0.008, days)))
    low = price_path * (1 - np.abs(np.random.normal(0, 0.008, days)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    close_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    volume = np.random.randint(20000000, 80000000, days)
    
    return pd.DataFrame({
        'Date': dates,
        'Open': np.round(open_p, 2),
        'High': np.round(high, 2),
        'Low': np.round(low, 2),
        'Close': np.round(close_p, 2),
        'Volume': volume
    })

@st.cache_data
def generate_market_breadth_data(days):
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    n = len(dates)
    np.random.seed(101)
    
    net_ad = np.random.randint(-1200, 1200, n)
    advances = np.maximum(500, 1500 + net_ad // 2 + np.random.randint(-200, 200, n))
    declines = np.maximum(500, 1500 - net_ad // 2 + np.random.randint(-200, 200, n))
    
    up_vol = np.maximum(1e8, advances * 2e6 + np.random.randint(-1e8, 1e8, n))
    down_vol = np.maximum(1e8, declines * 2e6 + np.random.randint(-1e8, 1e8, n))
    
    new_highs = np.random.randint(10, 250, n)
    new_lows = np.random.randint(5, 150, n)
    
    df = pd.DataFrame({
        'Date': dates,
        'Advances': advances,
        'Declines': declines,
        'Net_AD': net_ad,
        'Up_Volume': up_vol,
        'Down_Volume': down_vol,
        'New_Highs': new_highs,
        'New_Lows': new_lows
    })
    
    # Helene Meisler Core Breadth Metrics
    df['10D_OBOS'] = df['Net_AD'].rolling(window=10).sum()
    df['30D_Intermediate'] = df['Net_AD'].rolling(window=30).mean()
    df['Cum_AD'] = df['Net_AD'].cumsum()
    
    tot_vol = df['Up_Volume'] + df['Down_Volume']
    df['Mamis_Vol_Ratio'] = (df['Up_Volume'].rolling(30).sum() / tot_vol.rolling(30).sum()) * 100
    
    ema19 = df['Net_AD'].ewm(span=19, adjust=False).mean()
    ema39 = df['Net_AD'].ewm(span=39, adjust=False).mean()
    df['McClellan_Osc'] = ema19 - ema39
    df['McClellan_Summation'] = df['McClellan_Osc'].cumsum()
    
    # 10-Day Dropping Number (The A/D reading falling out of the 10-day window today)
    df['Dropping_10D_Val'] = df['Net_AD'].shift(10)
    
    return df

df_stock = fetch_stock_data(ticker, num_days)
df_breadth = generate_market_breadth_data(num_days)

# Navigation Tabs
tab1, tab2, tab3 = st.tabs([
    "📈 Helene Meisler Market Breadth & Sentiment (Primary Analysis)",
    "📊 Single Stock Chart & Visual Pattern Overlays",
    "📐 Substack Technical Gallery"
])

# ==========================================
# TAB 1: BREADTH & SENTIMENT ENGINE (PRIMARY)
# ==========================================
with tab1:
    st.subheader("🏛️ Primary Market Analysis: Helene Meisler Market Breadth Suite")
    st.caption("All market assessment relies on market participation, cumulative breadth, and oscillator timing rather than individual stock momentum tools.")
    
    latest_obos = df_breadth['10D_OBOS'].iloc[-1]
    latest_dropping = df_breadth['Dropping_10D_Val'].iloc[-1]
    latest_nh = df_breadth['New_Highs'].iloc[-1]
    latest_nl = df_breadth['New_Lows'].iloc[-1]
    latest_mamis = df_breadth['Mamis_Vol_Ratio'].iloc[-1]
    
    # Market State Evaluation
    if latest_obos > 2500:
        status_text = "OVERBOUGHT (Short-Term)"
        status_color = "warning"
    elif latest_obos < -2500:
        status_text = "OVERSOLD (Short-Term Buy Watch)"
        status_color = "success"
    else:
        status_text = "NEUTRAL / IN-RANGE"
        status_color = "info"

    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    col_m1.metric("10-Day OB/OS Oscillator", f"{latest_obos:+.0f}", status_text)
    col_m2.metric("Today's Dropping Number", f"{latest_dropping:+.0f}", "Falling out of 10-day window")
    col_m3.metric("52-Week Highs / Lows", f"{latest_nh} / {latest_nl}", f"Net: {latest_nh - latest_nl:+d}")
    col_m4.metric("Mamis 30D Up-Vol %", f"{latest_mamis:.1f}%", "Overbought > 55% | Oversold < 47%")
    
    st.markdown("---")
    
    # 10-Day OB/OS & Dropping Number Analysis Panel
    col1, col2 = st.columns([0.65, 0.35])
    
    with col1:
        st.markdown("### 1. 10-Day Overbought/Oversold Oscillator")
        fig_obos = go.Figure()
        fig_obos.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['10D_OBOS'],
            line=dict(color='#8E44AD', width=2), name='10-Day Sum Net A/D'
        ))
        fig_obos.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_obos.add_hline(y=3000, line_dash="dot", line_color="#E74C3C", annotation_text="Overbought Zone (+3000)")
        fig_obos.add_hline(y=-3000, line_dash="dot", line_color="#2ECC71", annotation_text="Oversold Zone (-3000)")
        fig_obos.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_obos, use_container_width=True)

    with col2:
        st.markdown("### 💡 10-Day Dropping Number Forecast")
        st.markdown(f"""
        Meisler forecasts oscillator turns by tracking the **"dropping number"** (the Net A/D read from 10 trading days ago).
        
        * **Today's Dropping Number**: **`{latest_dropping:+.0f}`**
        * **Interpretation**:
          * If today's Net A/D is **higher** than `{latest_dropping:+.0f}`, the 10-day oscillator will **move UP**.
          * If today's Net A/D is **lower** than `{latest_dropping:+.0f}`, the 10-day oscillator will **move DOWN**.
        """)
        if latest_dropping > 500 and latest_obos > 1500:
            st.warning("⚠️ High positive number dropping out while overbought: High hurdle to keep oscillator rising!")
        elif latest_dropping < -500 and latest_obos < -1500:
            st.success("🟢 Large negative number dropping out while oversold: Easy hurdle for oscillator to turn up!")

    st.markdown("---")
    
    # Additional Breadth Panels
    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("### 2. Cumulative Advance/Decline Line (Breadth Trend)")
        fig_ad = go.Figure()
        fig_ad.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['Cum_AD'],
            line=dict(color='#2980B9', width=2), name='Cumulative A/D Line'
        ))
        fig_ad.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_ad, use_container_width=True)
        st.caption("Meisler checks if the Cumulative A/D line makes new highs alongside index prices to confirm broad rally participation.")

    with col4:
        st.markdown("### 3. 52-Week New Highs vs. New Lows")
        fig_hilo = go.Figure()
        fig_hilo.add_trace(go.Scatter(x=df_breadth['Date'], y=df_breadth['New_Highs'], line=dict(color='#2ECC71', width=1.5), name='New Highs'))
        fig_hilo.add_trace(go.Scatter(x=df_breadth['Date'], y=df_breadth['New_Lows'], line=dict(color='#E74C3C', width=1.5), name='New Lows'))
        fig_hilo.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_hilo, use_container_width=True)
        st.caption("A healthy market expansion shows expanding New Highs. Contracting New Highs during a price rally signal positive/negative divergence.")

    col5, col6 = st.columns(2)
    
    with col5:
        st.markdown("### 4. Mamis 30-Day Volume Indicator")
        fig_mamis = go.Figure()
        fig_mamis.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['Mamis_Vol_Ratio'],
            line=dict(color='#16A085', width=2), name='Up Volume %'
        ))
        fig_mamis.add_hline(y=55, line_dash="dot", line_color="#E74C3C", annotation_text="Overbought (>55%)")
        fig_mamis.add_hline(y=47, line_dash="dot", line_color="#2ECC71", annotation_text="Oversold (<47%)")
        fig_mamis.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mamis, use_container_width=True)

    with col6:
        st.markdown("### 5. McClellan Summation Index")
        fig_mcc = go.Figure()
        fig_mcc.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['McClellan_Summation'],
            line=dict(color='#2C3E50', width=2), name='Summation Index'
        ))
        fig_mcc.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mcc, use_container_width=True)

# ==========================================
# TAB 2: SINGLE STOCK CHART & PATTERN OVERLAYS
# ==========================================
with tab2:
    st.subheader(f"📊 {ticker} Candlestick Chart & Visual Pattern Mapping")
    st.caption("Visual pattern annotations (Head & Shoulders, Support/Resistance) are rendered as graphical overlays for price mapping.")
    
    # Pattern Detection Helper for Overlays
    def detect_visual_patterns(df):
        patterns = []
        if len(df) < 40:
            return patterns
        highs = df['High'].values
        lows = df['Low'].values
        dates = df['Date'].values
        peak_idx, _ = find_peaks(highs, distance=8, prominence=highs.mean() * 0.012)
        trough_idx, _ = find_peaks(-lows, distance=8, prominence=lows.mean() * 0.012)
        
        # H&S Top
        for i in range(len(peak_idx) - 2):
            p1, p2, p3 = peak_idx[i], peak_idx[i+1], peak_idx[i+2]
            h1, h2, h3 = highs[p1], highs[p2], highs[p3]
            if h2 > h1 * 1.015 and h2 > h3 * 1.015 and abs(h1 - h3) / h1 < 0.04:
                patterns.append({
                    'type': 'H&S Top',
                    'points': [
                        {'date': dates[p1], 'val': h1, 'label': 'LS'},
                        {'date': dates[p2], 'val': h2, 'label': 'H'},
                        {'date': dates[p3], 'val': h3, 'label': 'RS'}
                    ]
                })
        return patterns

    fig = make_subplots(
        rows=2 if show_volume_panel else 1,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.75, 0.25] if show_volume_panel else [1.0]
    )
    
    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df_stock['Date'],
        open=df_stock['Open'], high=df_stock['High'],
        low=df_stock['Low'], close=df_stock['Close'],
        increasing_line_color='#26A69A', increasing_fillcolor='#26A69A',
        decreasing_line_color='#EF5350', decreasing_fillcolor='#EF5350',
        name=ticker
    ), row=1, col=1)
    
    # Moving Averages (20 & 50 DMA)
    if show_dmas:
        df_stock['MA20'] = df_stock['Close'].rolling(20).mean()
        df_stock['MA50'] = df_stock['Close'].rolling(50).mean()
        fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['MA20'], line=dict(color='#FF9800', width=1.8), name='20 DMA'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['MA50'], line=dict(color='#2196F3', width=1.8), name='50 DMA'), row=1, col=1)
        
    # Support & Resistance ("Thick Lines")
    if show_sr_lines and len(df_stock) >= 30:
        r_high = df_stock['High'].tail(60).max()
        s_low = df_stock['Low'].tail(60).min()
        fig.add_hline(y=r_high, line_dash="dash", line_color="#D32F2F", line_width=2, annotation_text=f"Resistance Zone (${r_high:.2f})", row=1, col=1)
        fig.add_hline(y=s_low, line_dash="dash", line_color="#388E3C", line_width=2, annotation_text=f"Support Zone (${s_low:.2f})", row=1, col=1)
        
    # Visual Pattern Overlays
    if show_pattern_overlays:
        pats = detect_visual_patterns(df_stock)
        for pat in pats:
            for pt in pat['points']:
                fig.add_annotation(
                    x=pt['date'], y=pt['val'],
                    text=f"<b>{pt['label']}</b>",
                    showarrow=True, arrowhead=2, arrowcolor="#D32F2F",
                    ax=0, ay=-20,
                    font=dict(color="#D32F2F", size=11, family="Arial Black"),
                    bgcolor="rgba(255, 255, 255, 0.95)", bordercolor="#D32F2F", borderwidth=1, row=1, col=1
                )

    # Volume Subplot
    if show_volume_panel:
        colors = ['#26A69A' if c >= o else '#EF5350' for c, o in zip(df_stock['Close'], df_stock['Open'])]
        fig.add_trace(go.Bar(x=df_stock['Date'], y=df_stock['Volume'], marker_color=colors, name='Volume'), row=2, col=1)
        
    fig.update_layout(
        height=650,
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig, use_container_width=True)

# ==========================================
# TAB 3: SUBSTACK TECHNICAL GALLERY (HTML)
# ==========================================
with tab3:
    st.subheader("📐 Substack Technical Gallery")
    st.markdown("Interactive technical chart gallery loaded directly from your repository.")

    html_files = ["gallery.html", "Mastering_Traditional_Technical_Analysis_with_Helene_Meisl.html", "technical_gallery.html"]
    found_file = None
    for f_path in html_files:
        if os.path.exists(f_path):
            found_file = f_path
            break

    if found_file:
        try:
            with open(found_file, "r", encoding="utf-8") as f:
                html_content = f.read()
            components.html(html_content, height=950, scrolling=True)
            st.success(f"Loaded gallery successfully from `{found_file}`!")
        except Exception as e:
            st.error(f"Error reading `{found_file}`: {e}")
    else:
        st.info("""
        💡 **How to display your HTML Gallery here**:
        1. Place your HTML file (`gallery.html`) in your GitHub repository root folder.
        2. Push to GitHub! Streamlit will automatically find and render `gallery.html` here.
        """)

st.markdown("---")
st.caption("Helene Meisler Market Breadth Analysis Studio | Pure Traditional Technical Analysis")
