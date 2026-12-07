import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO

try:
    from scipy.signal import find_peaks
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Technical Stock Analysis & Strict Pattern Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- HELPER: COMPANY NAME LOOKUP ---
COMPANY_NAME_CACHE = {
    "SPY": "SPDR S&P 500 ETF Trust",
    "QQQ": "Invesco QQQ Trust",
    "IWM": "iShares Russell 2000 ETF",
    "XLF": "Financial Select Sector SPDR Fund",
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
    "AMZN": "Amazon.com Inc.",
    "GOOGL": "Alphabet Inc.",
    "TSLA": "Tesla, Inc.",
    "META": "Meta Platforms, Inc.",
    "AMD": "Advanced Micro Devices, Inc.",
    "NFLX": "Netflix, Inc.",
}

def get_company_name(symbol):
    """Fetches official company or ETF name via yfinance with dictionary fallback."""
    clean_sym = symbol.strip().upper()
    if clean_sym in COMPANY_NAME_CACHE:
        return f"{COMPANY_NAME_CACHE[clean_sym]} ({clean_sym})"
    try:
        import yfinance as yf
        t = yf.Ticker(clean_sym)
        info = t.info
        name = info.get("longName") or info.get("shortName")
        if name:
            COMPANY_NAME_CACHE[clean_sym] = name
            return f"{name} ({clean_sym})"
    except Exception:
        pass
    return f"{clean_sym} Stock"

# --- HELPER: SAMPLE OHLCV DATA GENERATOR ---
def get_sample_ohlcv(days=250, symbol="SPY"):
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    np.random.seed(hash(symbol) % 10000)
    base_price = 450.0
    returns = np.random.normal(0.0006, 0.012, days)
    price_path = base_price * np.exp(np.cumsum(returns))
    
    high = price_path * (1 + np.abs(np.random.normal(0, 0.008, days)))
    low = price_path * (1 - np.abs(np.random.normal(0, 0.008, days)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    close_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    volume = np.random.randint(25000000, 85000000, days)
    
    return pd.DataFrame({
        'Date': dates,
        'Open': np.round(open_p, 2),
        'High': np.round(high, 2),
        'Low': np.round(low, 2),
        'Close': np.round(close_p, 2),
        'Volume': volume
    })

def fetch_live_stock_data(symbol, days):
    """Fetches live stock data directly via yfinance without auto-caching."""
    try:
        import yfinance as yf
        raw_data = yf.download(symbol, period=f"{days*2}d", interval="1d", progress=False)
        if not raw_data.empty:
            if isinstance(raw_data.columns, pd.MultiIndex):
                raw_data.columns = raw_data.columns.get_level_values(0)
            df = raw_data.tail(days).reset_index()
            return df
    except Exception:
        pass
    return get_sample_ohlcv(days, symbol)

# --- SIDEBAR NAVIGATION & DATA INPUT ---
st.sidebar.title("⚙️ App Navigation & Data Setup")

data_source = st.sidebar.radio(
    "Select Navigation Option",
    [
        "📖 User Guide & Quick Start",
        "Ticker Lookup (yfinance)",
        "Upload Stock Symbol List (CSV/TXT)",
        "Paste Stock Symbols",
        "Demo Stock Data"
    ],
    index=0
)

df_stock = None
ticker_name = "SPY"
full_stock_title = "SPDR S&P 500 ETF Trust (SPY)"

if data_source == "📖 User Guide & Quick Start":
    pass  # Handled in main panel render

elif data_source == "Ticker Lookup (yfinance)":
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔍 Stock Lookup Settings")
    col_t1, col_t2 = st.sidebar.columns(2)
    with col_t1:
        ticker_input = st.sidebar.text_input("Ticker Symbol", value="SPY").upper()
    with col_t2:
        timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)
    
    days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
    num_days = days_map[timeframe]
    ticker_name = ticker_input
    full_stock_title = get_company_name(ticker_input)
    df_stock = fetch_live_stock_data(ticker_input, num_days)

elif data_source == "Upload Stock Symbol List (CSV/TXT)":
    st.sidebar.markdown("---")
    st.sidebar.subheader("📁 Upload Symbol List")
    uploaded_file = st.sidebar.file_uploader("Upload Tickers File (.csv, .txt)", type=["csv", "txt"])
    timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years"], index=2)
    num_days = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500}[timeframe]
    
    if uploaded_file is not None:
        content = uploaded_file.read().decode('utf-8')
        tickers = [t.strip().upper() for t in content.replace(',', '\n').splitlines() if t.strip()]
        tickers = list(dict.fromkeys(tickers))
        if tickers:
            selected_ticker = st.sidebar.selectbox("Select Ticker from Uploaded List", tickers)
            ticker_name = selected_ticker
            full_stock_title = get_company_name(selected_ticker)
            df_stock = fetch_live_stock_data(selected_ticker, num_days)
        else:
            st.sidebar.error("No valid ticker symbols found in uploaded file.")
            df_stock = get_sample_ohlcv(num_days, "SPY")
            full_stock_title = "SPDR S&P 500 ETF Trust (SPY)"
    else:
        st.sidebar.info("Upload a text or CSV file containing stock symbols (e.g., SPY, QQQ, AAPL).")
        df_stock = get_sample_ohlcv(num_days, "SPY")
        full_stock_title = "SPDR S&P 500 ETF Trust (SPY)"

elif data_source == "Paste Stock Symbols":
    st.sidebar.markdown("---")
    st.sidebar.subheader("📋 Paste Ticker List")
    pasted_text = st.sidebar.text_area("Paste Tickers (comma or newline separated)", value="SPY, QQQ, AAPL, NVDA", height=100)
    timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year"], index=2)
    num_days = {"3 Months": 65, "6 Months": 125, "1 Year": 250}[timeframe]
    
    tickers = [t.strip().upper() for t in pasted_text.replace(',', '\n').splitlines() if t.strip()]
    tickers = list(dict.fromkeys(tickers))
    if tickers:
        selected_ticker = st.sidebar.selectbox("Select Ticker", tickers)
        ticker_name = selected_ticker
        full_stock_title = get_company_name(selected_ticker)
        df_stock = fetch_live_stock_data(selected_ticker, num_days)
    else:
        df_stock = get_sample_ohlcv(250, "SPY")
        full_stock_title = "SPDR S&P 500 ETF Trust (SPY)"

else:  # Demo Stock Data
    df_stock = get_sample_ohlcv(250, "SPY")
    ticker_name = "SPY"
    full_stock_title = "SPDR S&P 500 ETF Trust (SPY - Demo Data)"

# Download Template Section
sample_tickers_csv = "Ticker\nSPY\nQQQ\nAAPL\nNVDA\nMSFT\nAMZN\nGOOGL\nTSLA\n"
st.sidebar.markdown("---")
st.sidebar.markdown("### 📥 Sample Stock Tickers Template")
st.sidebar.download_button(
    label="Download Sample Tickers CSV",
    data=sample_tickers_csv,
    file_name="sample_stock_tickers.csv",
    mime="text/csv",
    help="Download this template CSV containing a list of stock symbols for uploading."
)

# --- SIDEBAR CHART & INDICATOR CONTROLS ---
if data_source != "📖 User Guide & Quick Start":
    st.sidebar.markdown("---")
    st.sidebar.header("🎯 Chart Controls & Overlays")
    chart_style = st.sidebar.radio("Chart Type", ["Candlesticks", "Line Chart (Close)"], index=0)

    st.sidebar.subheader("Technical Overlays (Defaults OFF)")
    selected_mas = st.sidebar.multiselect(
        "Moving Averages",
        ["20 SMA", "50 SMA", "200 SMA"],
        default=[]
    )

    show_bb = st.sidebar.checkbox("Show Bollinger Bands (20 SMA, 2 StdDev)", value=False)
    show_sr_levels = st.sidebar.checkbox("Show Support & Resistance Lines", value=False)

    st.sidebar.subheader("Geometric Pattern Recognition")
    show_strict_patterns = st.sidebar.checkbox("Strict Pattern Recognition", value=False)
    show_necklines = st.sidebar.checkbox("Draw Pattern Necklines", value=False)

    st.sidebar.subheader("Subplots")
    show_volume = st.sidebar.checkbox("Show Volume Subplot", value=False)
    show_rsi = st.sidebar.checkbox("Show RSI Subplot (14-period)", value=False)
    show_macd = st.sidebar.checkbox("Show MACD Subplot (12, 26, 9)", value=False)

    st.sidebar.subheader("Display Options")
    show_metrics = st.sidebar.checkbox("Show Summary Metric Cards", value=True)
    show_data_table = st.sidebar.checkbox("Show Data Table Expander", value=False)


# --- STRICT GEOMETRIC PATTERN ENGINE ---
def detect_strict_patterns(df):
    patterns = []
    if not HAS_SCIPY or len(df) < 40:
        return patterns

    highs = df['High'].values
    lows = df['Low'].values
    dates = df['Date'].values

    peak_indices, _ = find_peaks(highs, distance=8, prominence=highs.mean() * 0.012)
    trough_indices, _ = find_peaks(-lows, distance=8, prominence=lows.mean() * 0.012)

    # 1. STRICT HEAD & SHOULDERS TOP
    for i in range(len(peak_indices) - 2):
        p1, p2, p3 = peak_indices[i], peak_indices[i+1], peak_indices[i+2]
        h1, h2, h3 = highs[p1], highs[p2], highs[p3]
        
        if h2 > h1 * 1.015 and h2 > h3 * 1.015 and abs(h1 - h3) / h1 < 0.04:
            troughs_between = [t for t in trough_indices if p1 < t < p3]
            if len(troughs_between) >= 2:
                t1, t2 = troughs_between[0], troughs_between[-1]
                patterns.append({
                    'type': 'Head & Shoulders Top',
                    'points': [
                        {'idx': p1, 'date': dates[p1], 'val': h1, 'label': 'LS'},
                        {'idx': p2, 'date': dates[p2], 'val': h2, 'label': 'H'},
                        {'idx': p3, 'date': dates[p3], 'val': h3, 'label': 'RS'}
                    ],
                    'neckline': [(dates[t1], lows[t1]), (dates[t2], lows[t2])]
                })

    # 2. STRICT INVERSE HEAD & SHOULDERS (BOTTOM)
    for i in range(len(trough_indices) - 2):
        t1, t2, t3 = trough_indices[i], trough_indices[i+1], trough_indices[i+2]
        l1, l2, l3 = lows[t1], lows[t2], lows[t3]
        
        if l2 < l1 * 0.985 and l2 < l3 * 0.985 and abs(l1 - l3) / l1 < 0.04:
            peaks_between = [p for p in peak_indices if t1 < p < t3]
            if len(peaks_between) >= 2:
                p1, p2 = peaks_between[0], peaks_between[-1]
                patterns.append({
                    'type': 'Inverse H&S Bottom',
                    'points': [
                        {'idx': t1, 'date': dates[t1], 'val': l1, 'label': 'LS'},
                        {'idx': t2, 'date': dates[t2], 'val': l2, 'label': 'H'},
                        {'idx': t3, 'date': dates[t3], 'val': l3, 'label': 'RS'}
                    ],
                    'neckline': [(dates[p1], highs[p1]), (dates[p2], highs[p2])]
                })

    # 3. STRICT DOUBLE TOP
    for i in range(len(peak_indices) - 1):
        p1, p2 = peak_indices[i], peak_indices[i+1]
        h1, h2 = highs[p1], highs[p2]
        if abs(h1 - h2) / h1 < 0.015 and (p2 - p1) >= 10:
            troughs = [t for t in trough_indices if p1 < t < p2]
            if troughs and (h1 - lows[troughs[0]]) / h1 > 0.025:
                patterns.append({
                    'type': 'Double Top',
                    'points': [
                        {'idx': p1, 'date': dates[p1], 'val': h1, 'label': 'DT1'},
                        {'idx': p2, 'date': dates[p2], 'val': h2, 'label': 'DT2'}
                    ]
                })

    # 4. STRICT DOUBLE BOTTOM
    for i in range(len(trough_indices) - 1):
        t1, t2 = trough_indices[i], trough_indices[i+1]
        l1, l2 = lows[t1], lows[t2]
        if abs(l1 - l2) / l1 < 0.015 and (t2 - t1) >= 10:
            peaks = [p for p in peak_indices if t1 < p < t2]
            if peaks and (highs[peaks[0]] - l1) / l1 > 0.025:
                patterns.append({
                    'type': 'Double Bottom',
                    'points': [
                        {'idx': t1, 'date': dates[t1], 'val': l1, 'label': 'DB1'},
                        {'idx': t2, 'date': dates[t2], 'val': l2, 'label': 'DB2'}
                    ]
                })

    return patterns


# =========================================================
# MAIN RENDER: USER GUIDE OR CHART STUDIO
# =========================================================

if data_source == "📖 User Guide & Quick Start":
    st.title("📖 Welcome to Technical Stock Analysis & Strict Pattern Studio")
    st.markdown("""
    Welcome! This dashboard provides **uncluttered, professional technical analysis** inspired by **Helene Meisler's** traditional market methodology.
    
    Follow this simple step-by-step guide to get started:
    """)
    
    c1, c2 = st.columns([1, 1])
    with c1:
        st.info("""
        ### 🔍 Step 1: Select Input Method (Left Sidebar)
        * **Ticker Lookup (yfinance)**: Search any stock or ETF symbol (e.g. `SPY`, `AAPL`, `QQQ`, `NVDA`).
        * **Upload Stock Symbol List**: Drag & drop your own `.csv` or `.txt` list of tickers.
        * **Paste Stock Symbols**: Copy and paste raw ticker symbols separated by commas or lines.
        """)
        
        st.success("""
        ### 📊 Step 2: Choose Chart Style & Overlays
        * **Clean Defaults**: The chart loads with **zero clutter** by default.
        * **Moving Averages**: Toggle **20 SMA**, **50 SMA**, or **200 SMA** individually.
        * **Bollinger Bands**: View 20-period upper/lower volatility bands.
        * **Support & Resistance**: Dynamic horizontal dashed lines marking 60-day peaks & floors.
        """)
        
    with c2:
        st.warning("""
        ### 📐 Step 3: Strict Pattern Recognition
        * **No 'Loosey-Goosey' Approximations**: Geometric ratio checks enforce strict mathematical criteria (Head > 1.5% above shoulders, shoulders symmetrical within 4%).
        * **Clean Peak Markers**:
          * `LS` = Left Shoulder
          * `H` = Head
          * `RS` = Right Shoulder
          * `DT1 / DT2` = Double Top Puts
          * `DB1 / DB2` = Double Bottom Puts
        * **Dash-Dot Necklines**: Optional subtle trendlines connecting pattern pivots.
        """)
        
        st.error("""
        ### 📉 Step 4: Subplots & Metrics
        * **Volume**: Colored volume bars with a 20-day moving average.
        * **RSI (14)**: Relative Strength Index with 70 overbought and 30 oversold boundary lines.
        * **MACD (12, 26, 9)**: Moving Average Convergence Divergence histogram and signal line.
        """)

    st.markdown("---")
    st.markdown("### 🚀 Ready to analyze? Select **'Ticker Lookup (yfinance)'** or another input method in the left sidebar menu to begin!")

else:
    # --- CHART VIEW ---
    st.title(f"📈 {full_stock_title}")

    # Top Expandable Quick Instructions
    with st.expander("❓ Quick UI Guide & How-To Instructions (Click to Expand)"):
        st.markdown("""
        * **Sidebar Menu**: Switch stock input methods or upload your custom ticker list.
        * **Chart Overlays**: Turn moving averages, Bollinger Bands, and support/resistance lines on or off in the left sidebar under *Chart Controls & Overlays*.
        * **Pattern Markers**: Check *Strict Pattern Recognition* in the sidebar to display clean `LS`, `H`, `RS` labels on strictly verified geometric chart formations.
        * **Subplots**: Scroll down in the left sidebar to enable *Volume*, *RSI*, or *MACD* subplots.
        """)

    if df_stock is not None and not df_stock.empty:
        col_mapping = {col: col.capitalize() for col in df_stock.columns}
        df_stock = df_stock.rename(columns=col_mapping)
        
        required_cols = ['Date', 'Open', 'High', 'Low', 'Close']
        missing_cols = [c for c in required_cols if c not in df_stock.columns]
        
        if missing_cols:
            st.error(f"Missing columns: {', '.join(missing_cols)}")
        else:
            df_stock['Date'] = pd.to_datetime(df_stock['Date'])
            df_stock = df_stock.sort_values('Date').reset_index(drop=True)
            if 'Volume' not in df_stock.columns:
                df_stock['Volume'] = 0

            # Technical Indicator Calculations
            df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
            df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
            df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()
            
            std20 = df_stock['Close'].rolling(20).std()
            df_stock['BB_Upper'] = df_stock['SMA20'] + (2 * std20)
            df_stock['BB_Lower'] = df_stock['SMA20'] - (2 * std20)
            
            # RSI
            delta = df_stock['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 1e-9)
            df_stock['RSI'] = 100 - (100 / (1 + rs))
            
            # MACD
            ema12 = df_stock['Close'].ewm(span=12, adjust=False).mean()
            ema26 = df_stock['Close'].ewm(span=26, adjust=False).mean()
            df_stock['MACD'] = ema12 - ema26
            df_stock['MACD_Signal'] = df_stock['MACD'].ewm(span=9, adjust=False).mean()
            df_stock['MACD_Hist'] = df_stock['MACD'] - df_stock['MACD_Signal']

            # Dynamic Subplots Structure
            subplots_config = [("price", f"{full_stock_title} - Price Chart")]
            if show_rsi:
                subplots_config.append(("rsi", "RSI (14)"))
            if show_macd:
                subplots_config.append(("macd", "MACD (12, 26, 9)"))
            if show_volume:
                subplots_config.append(("volume", "Volume"))

            rows = len(subplots_config)
            titles = [cfg[1] for cfg in subplots_config]

            if rows == 1:
                row_heights = [1.0]
            elif rows == 2:
                row_heights = [0.75, 0.25]
            elif rows == 3:
                row_heights = [0.55, 0.22, 0.23]
            elif rows == 4:
                row_heights = [0.48, 0.17, 0.17, 0.18]

            fig = make_subplots(
                rows=rows, cols=1, shared_xaxes=True,
                vertical_spacing=0.04, row_heights=row_heights,
                subplot_titles=titles
            )

            # 1. Main Price Trace
            if chart_style == "Candlesticks":
                fig.add_trace(go.Candlestick(
                    x=df_stock['Date'],
                    open=df_stock['Open'],
                    high=df_stock['High'],
                    low=df_stock['Low'],
                    close=df_stock['Close'],
                    increasing_line_color='#26A69A', increasing_fillcolor='#26A69A',
                    decreasing_line_color='#EF5350', decreasing_fillcolor='#EF5350',
                    name="Candlesticks"
                ), row=1, col=1)
            else:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['Close'],
                    line=dict(color='#1E88E5', width=2),
                    name="Close Price"
                ), row=1, col=1)

            # Bollinger Bands
            if show_bb:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['BB_Upper'],
                    line=dict(color='rgba(155, 89, 182, 0.6)', width=1.2, dash='dash'),
                    name="BB Upper"
                ), row=1, col=1)
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['BB_Lower'],
                    line=dict(color='rgba(155, 89, 182, 0.6)', width=1.2, dash='dash'),
                    fill='tonexty', fillcolor='rgba(155, 89, 182, 0.05)',
                    name="BB Lower"
                ), row=1, col=1)

            # Moving Averages
            if "20 SMA" in selected_mas:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['SMA20'],
                    line=dict(color='#FF9800', width=2.5), name="20 SMA"
                ), row=1, col=1)
            if "50 SMA" in selected_mas:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['SMA50'],
                    line=dict(color='#2196F3', width=2.5), name="50 SMA"
                ), row=1, col=1)
            if "200 SMA" in selected_mas:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['SMA200'],
                    line=dict(color='#9C27B0', width=3.0), name="200 SMA"
                ), row=1, col=1)

            # Support & Resistance Lines
            if show_sr_levels and len(df_stock) >= 30:
                recent_high = df_stock['High'].tail(60).max()
                recent_low = df_stock['Low'].tail(60).min()
                fig.add_hline(y=recent_high, line_dash="dash", line_color="#D32F2F", line_width=1.5,
                              annotation_text=f"Resistance (${recent_high:.2f})", annotation_position="top right", row=1, col=1)
                fig.add_hline(y=recent_low, line_dash="dash", line_color="#388E3C", line_width=1.5,
                              annotation_text=f"Support (${recent_low:.2f})", annotation_position="bottom right", row=1, col=1)

            # --- STRICT PATTERN ANNOTATIONS ---
            detected_patterns = []
            if show_strict_patterns:
                detected_patterns = detect_strict_patterns(df_stock)
                
                for pat in detected_patterns:
                    pt_color = "#D32F2F" if "Top" in pat['type'] else "#388E3C"
                    
                    for pt in pat['points']:
                        is_top = "Top" in pat['type'] or pt['label'] in ['LS', 'H', 'RS', 'DT1', 'DT2']
                        ay_val = -18 if is_top else 18
                        
                        fig.add_annotation(
                            x=pt['date'], y=pt['val'],
                            text=f"<b>{pt['label']}</b>",
                            showarrow=True, arrowhead=2, arrowsize=0.8, arrowcolor=pt_color,
                            ax=0, ay=ay_val,
                            font=dict(color=pt_color, size=11, family="Arial Black"),
                            bgcolor="rgba(255, 255, 255, 0.9)",
                            bordercolor=pt_color, borderwidth=1, row=1, col=1
                        )
                    
                    if show_necklines and 'neckline' in pat:
                        (n_d1, n_v1), (n_d2, n_v2) = pat['neckline']
                        fig.add_trace(go.Scatter(
                            x=[n_d1, n_d2], y=[n_v1, n_v2],
                            mode='lines+text',
                            line=dict(color=pt_color, width=1.5, dash='dashdot'),
                            name=f"{pat['type']} Neckline",
                            text=["", f"<b>{pat['type']} Neckline</b>"],
                            textposition="top right"
                        ), row=1, col=1)

            # Subplots
            for idx, (stype, stitle) in enumerate(subplots_config[1:], start=2):
                if stype == "rsi":
                    fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['RSI'], line=dict(color='#8E44AD', width=2), name="RSI (14)"), row=idx, col=1)
                    fig.add_hline(y=70, line_dash="dash", line_color="#E74C3C", line_width=1, row=idx, col=1)
                    fig.add_hline(y=30, line_dash="dash", line_color="#2ECC71", line_width=1, row=idx, col=1)
                elif stype == "macd":
                    fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['MACD'], line=dict(color='#2980B9', width=2), name="MACD"), row=idx, col=1)
                    fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['MACD_Signal'], line=dict(color='#E67E22', width=2), name="Signal"), row=idx, col=1)
                    colors_m = ['#2ECC71' if h >= 0 else '#E74C3C' for h in df_stock['MACD_Hist']]
                    fig.add_trace(go.Bar(x=df_stock['Date'], y=df_stock['MACD_Hist'], marker_color=colors_m, name="Hist"), row=idx, col=1)
                elif stype == "volume":
                    colors_v = ['#26A69A' if c >= o else '#EF5350' for c, o in zip(df_stock['Close'], df_stock['Open'])]
                    fig.add_trace(go.Bar(x=df_stock['Date'], y=df_stock['Volume'], marker_color=colors_v, name="Volume"), row=idx, col=1)

            fig.update_layout(
                height=800 if rows >= 3 else 620,
                xaxis_rangeslider_visible=False,
                template="plotly_white",
                margin=dict(l=20, r=20, t=50, b=20),
                hovermode="x unified"
            )
            
            st.plotly_chart(fig, use_container_width=True)

            # Strict Pattern Status Message
            if show_strict_patterns:
                if detected_patterns:
                    pat_names = ", ".join([p['type'] for p in detected_patterns])
                    st.success(f"🎯 **Strict Patterns Verified**: Detected **{pat_names}** meeting strict geometric ratio criteria.")
                else:
                    st.info("ℹ️ **Strict Pattern Engine**: No classic patterns (Head & Shoulders / Double Top / Double Bottom) in this timeframe met strict ratio criteria. (No false/loose approximations applied).")

            # Metric Cards
            if show_metrics:
                st.markdown("### 📊 Summary Metrics & Price Action")
                latest = df_stock.iloc[-1]
                prev = df_stock.iloc[-2] if len(df_stock) > 1 else latest
                change = latest['Close'] - prev['Close']
                pct_change = (change / prev['Close']) * 100

                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Latest Close", f"${latest['Close']:.2f}", f"{change:+.2f} ({pct_change:+.2f}%)")
                m2.metric("Day High / Low", f"${latest['High']:.2f} / ${latest['Low']:.2f}")
                m3.metric("20 SMA", f"${latest['SMA20']:.2f}" if pd.notnull(latest['SMA20']) else "N/A")
                m4.metric("50 SMA", f"${latest['SMA50']:.2f}" if pd.notnull(latest['SMA50']) else "N/A")
                m5.metric("RSI (14)", f"${latest['RSI']:.1f}" if pd.notnull(latest['RSI']) else "N/A")

            # Data Table Expander
            if show_data_table:
                st.markdown("---")
                with st.expander("📄 View Dataset Table"):
                    st.dataframe(df_stock[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI']], use_container_width=True)
