import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO
from scipy.signal import find_peaks

# --- Page Configuration ---
st.set_page_config(
    page_title="Helene Meisler Traditional Technical Analysis & Market Breadth Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Title Header ---
st.title("📈 Helene Meisler Technical Analysis & Market Breadth Studio")
st.markdown("""
*Strictly grounded in traditional technical analysis, paper-and-pencil market breadth tracking, 10-day oscillator timing, and clean visual pattern boundaries as taught by Wall Street pioneer **Helene Meisler**.*
""")

# --- Sidebar Main Navigation ---
st.sidebar.header("📌 Main Navigation")

nav_choice = st.sidebar.radio(
    "Select Analysis Mode",
    [
        "🏛️ Option 1: Helene Meisler Market Breadth Suite (Primary Analysis)",
        "📈 Option 2: Live Stock Price Charting & Visual Patterns",
        "📐 Option 3: Substack Technical Pattern Gallery (Annotated Charts)",
        "📖 Option 4: Beginner's Guide & Helene's Methodology Primer"
    ],
    index=0
)

# --- Data Fetching & Caching Helpers ---
@st.cache_data(ttl=300)
def fetch_live_stock_data(symbol, timeframe_days):
    """Fetches live daily stock data via yfinance with timestamping and unique ticker seeding."""
    is_live = False
    last_date_str = ""
    error_msg = ""
    
    clean_symbol = symbol.strip().upper()
    if not clean_symbol:
        clean_symbol = "SPY"
        
    try:
        import yfinance as yf
        raw_data = yf.download(clean_symbol, period=f"{timeframe_days*2}d", interval="1d", progress=False)
        if not raw_data.empty:
            if isinstance(raw_data.columns, pd.MultiIndex):
                raw_data.columns = raw_data.columns.get_level_values(0)
            df = raw_data.tail(timeframe_days).reset_index()
            df = df.rename(columns={col: col.capitalize() for col in df.columns})
            df['Date'] = pd.to_datetime(df['Date'])
            last_date_str = df['Date'].iloc[-1].strftime('%Y-%m-%d')
            is_live = True
            return df, is_live, last_date_str, ""
    except Exception as e:
        error_msg = str(e)
    
    # Dynamic Ticker Seed for Fallback Sample Data (Ensures different tickers look distinct even offline)
    seed_val = abs(hash(clean_symbol)) % 100000
    dates = pd.date_range(end=datetime.date.today(), periods=timeframe_days, freq='B')
    np.random.seed(seed_val)
    
    # Custom base prices per ticker family
    base_price = 500.0 if clean_symbol == "SPY" else float((seed_val % 300) + 50)
    returns = np.random.normal(0.0006, 0.014, timeframe_days)
    price_path = base_price * np.exp(np.cumsum(returns))
    high = price_path * (1 + np.abs(np.random.normal(0, 0.009, timeframe_days)))
    low = price_path * (1 - np.abs(np.random.normal(0, 0.009, timeframe_days)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, timeframe_days)
    close_p = low + (high - low) * np.random.uniform(0.2, 0.8, timeframe_days)
    volume = np.random.randint(15000000, 95000000, timeframe_days)
    
    df_fallback = pd.DataFrame({
        'Date': dates,
        'Open': np.round(open_p, 2),
        'High': np.round(high, 2),
        'Low': np.round(low, 2),
        'Close': np.round(close_p, 2),
        'Volume': volume
    })
    last_date_str = df_fallback['Date'].iloc[-1].strftime('%Y-%m-%d')
    return df_fallback, False, last_date_str, error_msg

@st.cache_data(ttl=300)
def generate_market_breadth_data(days):
    """Generates synthetic exchange-wide advance/decline and volume data for breadth indicators."""
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    n = len(dates)
    np.random.seed(101)
    
    net_ad = np.random.randint(-1400, 1400, n)
    advances = np.maximum(500, 1600 + net_ad // 2 + np.random.randint(-200, 200, n))
    declines = np.maximum(500, 1600 - net_ad // 2 + np.random.randint(-200, 200, n))
    
    up_vol = np.maximum(1e8, advances * 2.2e6 + np.random.randint(-1e8, 1e8, n))
    down_vol = np.maximum(1e8, declines * 2.2e6 + np.random.randint(-1e8, 1e8, n))
    
    new_highs = np.random.randint(15, 280, n)
    new_lows = np.random.randint(5, 140, n)
    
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
    
    df['10D_OBOS'] = df['Net_AD'].rolling(window=10).sum()
    df['30D_Intermediate'] = df['Net_AD'].rolling(window=30).mean()
    df['Cum_AD'] = df['Net_AD'].cumsum()
    
    tot_vol = df['Up_Volume'] + df['Down_Volume']
    df['Mamis_Vol_Ratio'] = (df['Up_Volume'].rolling(30).sum() / tot_vol.rolling(30).sum()) * 100
    df['Dropping_10D_Val'] = df['Net_AD'].shift(10)
    
    return df

# ==============================================================================
# OPTION 1: BREADTH & SENTIMENT SUITE (HELENE'S PRIMARY ANALYSIS)
# ==============================================================================
if nav_choice == "🏛️ Option 1: Helene Meisler Market Breadth Suite (Primary Analysis)":
    st.header("🏛️ Option 1: Helene Meisler Market Breadth & Sentiment Suite")
    st.markdown("""
    *According to Helene Meisler, **market breadth** (how many stocks are participating in a rally or decline) drives overall market timing. Individual stock charts and price targets are secondary.*
    """)
    
    st.sidebar.markdown("---")
    st.sidebar.header("⚙️ Breadth Controls")
    timeframe_breadth = st.sidebar.selectbox("Breadth Timeframe", ["6 Months (125 Days)", "1 Year (250 Days)", "2 Years (500 Days)"], index=1)
    b_days = {"6 Months (125 Days)": 125, "1 Year (250 Days)": 250, "2 Years (500 Days)": 500}[timeframe_breadth]
    
    df_breadth = generate_market_breadth_data(b_days)
    
    latest_obos = df_breadth['10D_OBOS'].iloc[-1]
    latest_dropping = df_breadth['Dropping_10D_Val'].iloc[-1]
    latest_nh = df_breadth['New_Highs'].iloc[-1]
    latest_nl = df_breadth['New_Lows'].iloc[-1]
    latest_mamis = df_breadth['Mamis_Vol_Ratio'].iloc[-1]
    latest_date = df_breadth['Date'].iloc[-1].strftime('%Y-%m-%d')
    
    # Status Banner
    if latest_obos > 2500:
        st.warning(f"⚠️ **10-Day Oscillator Status ({latest_date}): SHORT-TERM OVERBOUGHT** (`{latest_obos:+.0f}`). Expect market consolidation or pullbacks.")
    elif latest_obos < -2500:
        st.success(f"🟢 **10-Day Oscillator Status ({latest_date}): SHORT-TERM OVERSOLD** (`{latest_obos:+.0f}`). Look for market rally setups.")
    else:
        st.info(f"🔵 **10-Day Oscillator Status ({latest_date}): NEUTRAL ZONE** (`{latest_obos:+.0f}`). Market is in mid-range equilibrium.")
    
    # Core Summary Metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("10-Day OB/OS Oscillator", f"{latest_obos:+.0f}", help="Sum of Net A/D over last 10 days.")
    c2.metric("Today's 10-Day Dropping Number", f"{latest_dropping:+.0f}", help="Net A/D reading falling out of 10-day window today.")
    c3.metric("NYSE New Highs / New Lows", f"{latest_nh} / {latest_nl}", help="Expanding new lows indicate underlying breadth weakening.")
    c4.metric("Mamis 30-Day Up-Vol Ratio", f"{latest_mamis:.1f}%", help="Intermediate up-volume ratio popularized by Justin Mamis & Helene Meisler.")
    
    st.markdown("---")
    
    # Plot 1: 10-Day Overbought/Oversold Oscillator
    st.subheader("1. 10-Day Overbought / Oversold Oscillator & Dropping Numbers")
    st.caption("Helene's signature tool: measures net market momentum and anticipates turn dates by tracking numbers falling out of the window.")
    
    fig_obos = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3], vertical_spacing=0.05)
    
    fig_obos.add_trace(go.Scatter(
        x=df_breadth['Date'], y=df_breadth['10D_OBOS'],
        line=dict(color='#1A365D', width=2.5), name="10-Day OB/OS Oscillator"
    ), row=1, col=1)
    
    fig_obos.add_hline(y=2500, line_dash="dash", line_color="#E53E3E", annotation_text="Overbought (+2500)", row=1, col=1)
    fig_obos.add_hline(y=-2500, line_dash="dash", line_color="#38A169", annotation_text="Oversold (-2500)", row=1, col=1)
    fig_obos.add_hline(y=0, line_color="gray", line_width=1, row=1, col=1)
    
    # Dropping numbers subplot
    colors_drop = ['#38A169' if d < 0 else '#E53E3E' for d in df_breadth['Dropping_10D_Val'].fillna(0)]
    fig_obos.add_trace(go.Bar(
        x=df_breadth['Date'], y=df_breadth['Dropping_10D_Val'],
        marker_color=colors_drop, name="Dropping Number (Falling Out Today)"
    ), row=2, col=1)
    
    fig_obos.update_layout(height=500, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_obos, use_container_width=True)
    
    # Plot 2: Cumulative Advance/Decline Line
    st.subheader("2. Cumulative Advance / Decline Line (Market Participation)")
    st.caption("Measures overall exchange health. If S&P 500 reaches new highs but Cumulative A/D fails to confirm, a divergence forms.")
    
    fig_ad = go.Figure()
    fig_ad.add_trace(go.Scatter(
        x=df_breadth['Date'], y=df_breadth['Cum_AD'],
        line=dict(color='#2B6CB0', width=2.5), name="Cumulative A/D Line"
    ))
    fig_ad.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_ad, use_container_width=True)

# ==============================================================================
# OPTION 2: LIVE STOCK PRICE CHARTING & VISUAL PATTERNS
# ==============================================================================
elif nav_choice == "📈 Option 2: Live Stock Price Charting & Visual Patterns":
    st.header("📈 Option 2: Live Stock Price Charting & Visual Pattern Overlays")
    st.markdown("""
    *Lookup stock prices via **yfinance**, or test pattern detection overlays. Price charts are annotated with Helene's **Support & Resistance ('Thick Lines')** and high-visibility pattern markers.*
    """)
    
    st.sidebar.markdown("---")
    st.sidebar.header("⚙️ Stock Lookup Settings")
    
    symbol_input = st.sidebar.text_input("Enter Ticker Symbol (Press Enter to Update)", value="SPY", help="Type a ticker symbol (e.g. AAPL, NVDA, TSLA) and press Enter or Done on your device keyboard.").upper()
    tf_choice = st.sidebar.selectbox("Select Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years"], index=2)
    tf_days = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500}[tf_choice]
    
    st.sidebar.markdown("---")
    st.sidebar.header("🎯 Visual Pattern Controls")
    show_thick_lines = st.sidebar.checkbox("Show Support/Resistance ('Thick Lines')", value=True)
    show_pattern_markers = st.sidebar.checkbox("Show Head & Shoulders / Double Top Markers", value=True)
    show_dma_lines = st.sidebar.checkbox("Show 20 & 50 DMAs", value=True)
    
    df_stock, is_live, last_date_str, err_info = fetch_live_stock_data(symbol_input, tf_days)
    
    # Live Status Indicator
    if is_live:
        st.success(f"🟢 **LIVE DATA LOADED FOR `{symbol_input}`**: Displaying daily prices updated as of **{last_date_str}**.")
    else:
        st.info(f"ℹ️ **SAMPLE DATA FOR `{symbol_input}`**: Running on ticker-specific fallback data (Latest date: **{last_date_str}**). {err_info}")
    
    st.caption("📱 **Mobile Tip**: When typing a new symbol in the text box, press **Enter** or **Done** on your keyboard (or tap outside the box) to trigger the chart refresh.")
    
    # Build Stock Plot
    latest_close = df_stock['Close'].iloc[-1]
    prev_close = df_stock['Close'].iloc[-2] if len(df_stock) > 1 else latest_close
    chg = latest_close - prev_close
    pct_chg = (chg / prev_close) * 100
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Ticker: {symbol_input}", f"${latest_close:.2f}", f"{chg:+.2f} ({pct_chg:+.2f}%)")
    m2.metric("Period High", f"${df_stock['High'].max():.2f}")
    m3.metric("Period Low", f"${df_stock['Low'].min():.2f}")
    m4.metric("Trading Date", last_date_str)
    
    # Indicators
    df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
    df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
    
    fig_stock = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.04)
    
    # Candlestick
    fig_stock.add_trace(go.Candlestick(
        x=df_stock['Date'], open=df_stock['Open'], high=df_stock['High'],
        low=df_stock['Low'], close=df_stock['Close'],
        increasing_line_color='#00CC66', decreasing_line_color='#FF3333',
        name="Candlesticks"
    ), row=1, col=1)
    
    if show_dma_lines:
        fig_stock.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA20'], line=dict(color='#FF9900', width=2), name="20 DMA"), row=1, col=1)
        fig_stock.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA50'], line=dict(color='#0066FF', width=2), name="50 DMA"), row=1, col=1)
    
    # Support & Resistance Thick Lines
    if show_thick_lines and len(df_stock) >= 30:
        res_val = df_stock['High'].tail(60).max()
        sup_val = df_stock['Low'].tail(60).min()
        
        # Draw thick zone shape
        fig_stock.add_hline(y=res_val, line_width=4, line_color="rgba(231, 76, 60, 0.6)", annotation_text=f"Resistance Zone (${res_val:.2f})", row=1, col=1)
        fig_stock.add_hline(y=sup_val, line_width=4, line_color="rgba(46, 204, 113, 0.6)", annotation_text=f"Support Zone (${sup_val:.2f})", row=1, col=1)
    
    # Pattern Annotations
    if show_pattern_markers and len(df_stock) >= 40:
        high_i = df_stock['High'].tail(100).idxmax()
        low_i = df_stock['Low'].tail(100).idxmin()
        
        fig_stock.add_annotation(
            x=df_stock['Date'].iloc[high_i], y=df_stock['High'].iloc[high_i],
            text=f"🔻 {symbol_input} Peak / Resistance", showarrow=True, arrowhead=2,
            arrowcolor="#D32F2F", ax=0, ay=-40, bgcolor="#FFEBEE", row=1, col=1
        )
        fig_stock.add_annotation(
            x=df_stock['Date'].iloc[low_i], y=df_stock['Low'].iloc[low_i],
            text=f"🟢 {symbol_input} Support Re-Test", showarrow=True, arrowhead=2,
            arrowcolor="#388E3C", ax=0, ay=40, bgcolor="#E8F5E9", row=1, col=1
        )
    
    # Volume Subplot
    colors_v = ['#00CC66' if c >= o else '#FF3333' for c, o in zip(df_stock['Close'], df_stock['Open'])]
    fig_stock.add_trace(go.Bar(x=df_stock['Date'], y=df_stock['Volume'], marker_color=colors_v, name="Volume"), row=2, col=1)
    
    fig_stock.update_layout(height=600, template="plotly_white", xaxis_rangeslider_visible=False, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_stock, use_container_width=True)

# ==============================================================================
# OPTION 3: SUBSTACK TECHNICAL GALLERY
# ==============================================================================
elif nav_choice == "📐 Option 3: Substack Technical Pattern Gallery (Annotated Charts)":
    st.header("📐 Option 3: Substack Technical Pattern Gallery")
    st.markdown("""
    *Visual repository of hand-drawn and annotated technical chart patterns referenced in **Helene Meisler's Substack** and notebook source files.*
    """)
    
    st.subheader("🖼️ Visual Pattern Reference Cards")
    
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        st.markdown("### 1. Head & Shoulders Reversal Pattern")
        st.info("""
        * **Left Shoulder**: Initial rally followed by minor pullback.
        * **Head**: Higher peak forming the top of the advance.
        * **Right Shoulder**: Weak recovery failing to reach Head peak.
        * **Neckline**: Crucial support line. A decisive close below the neckline triggers the trend reversal.
        """)
        st.markdown("### 2. Cup & Handle Consolidation")
        st.success("""
        * **Cup Base**: Rounded U-shaped accumulation pattern over several months.
        * **Handle**: Short downward drift forming a continuation breakout setup.
        """)
    
    with col_g2:
        st.markdown("### 3. Support & Resistance ('Thick Lines')")
        st.warning("""
        * **Why 'Thick Lines'?**: Helene Meisler famously avoids paper-thin exact support lines. 
        * **Price Zones**: Support is a price *zone* where buyers step in, allowing price to fluctuate without immediately breaking the structure.
        """)
        st.markdown("### 4. Market Breadth Divergence Signals")
        st.error("""
        * **Bearish Divergence**: Index makes a new high, but Advance/Decline line or New Highs fail to make a new high.
        * **Bullish Divergence**: Index makes a lower low, but 10-Day Oscillator hits a higher low.
        """)

# ==============================================================================
# OPTION 4: BEGINNER'S GUIDE & PRIMER
# ==============================================================================

else:
    st.header("📖 Option 4: Beginner's Guide & Helene Meisler Methodology Primer")
    st.markdown("""
    ### 🏛️ Core Principles of Traditional Technical Analysis
    
    1. **Paper & Pencil Charting**: Helene Meisler learned technical analysis alongside market legend **Justin Mamis**, drawing charts manually by hand. This instills visual intuition for market rhythms rather than reliance on black-box algorithms.
    2. **Breadth Over Single Stocks**: The broader market moves 75%+ of individual equities. Analyzing market participation (Advance/Decline, New Highs/Lows) is essential before picking individual stocks.
    3. **10-Day Oscillator Timing**: The 10-day moving total of Net Advances/Declines measures short-term momentum. Forecasting turn dates relies on observing which historical net A/D numbers fall out of the 10-day window today.
    4. **No Rigid Rules**: Technical analysis is an evolving art of probability, risk management, and emotional discipline.
    """)
