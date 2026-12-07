import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO
from scipy.signal import find_peaks

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Technical Stock Analysis & Strict Pattern Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- COMPANY NAME DIRECTORY & LOOKUP ---
COMPANY_NAMES = {
    "SPY": "SPDR S&P 500 ETF Trust",
    "QQQ": "Invesco QQQ Trust",
    "IWM": "iShares Russell 2000 ETF",
    "XLF": "Financial Select Sector SPDR Fund",
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
    "AMZN": "Amazon.com, Inc.",
    "GOOGL": "Alphabet Inc.",
    "TSLA": "Tesla, Inc.",
    "META": "Meta Platforms, Inc.",
    "AMD": "Advanced Micro Devices, Inc.",
    "BRK-B": "Berkshire Hathaway Inc.",
    "JPM": "JPMorgan Chase & Co.",
    "V": "Visa Inc."
}

def get_company_name(symbol):
    """Returns official company name or falls back to symbol."""
    sym = symbol.upper().strip()
    if sym in COMPANY_NAMES:
        return f"{COMPANY_NAMES[sym]} ({sym})"
    try:
        import yfinance as yf
        info = yf.Ticker(sym).info
        name = info.get('longName') or info.get('shortName')
        if name:
            COMPANY_NAMES[sym] = name
            return f"{name} ({sym})"
    except Exception:
        pass
    return f"Stock Symbol ({sym})"

# --- SIDEBAR NAVIGATION ---
st.sidebar.title("🧭 Navigation & Setup")
nav_option = st.sidebar.radio(
    "Select View Option",
    ["📖 User Guide & Quick Start", "📊 Interactive Stock Charting Studio"],
    index=0
)

# === VIEW 1: USER GUIDE & QUICK START ===
if nav_option == "📖 User Guide & Quick Start":
    st.title("📖 Beginner's Guide & Step-by-Step Instructions")
    st.markdown("""
    Welcome! This dashboard is designed for clear, traditional technical analysis.
    Whether you are a seasoned analyst or new to chart technology, this simple guide will help you get started.
    """)
    
    st.markdown("---")
    
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.info("""
        ### 👈 1. The Left Panel ("The Control Desk")
        Think of the left panel as your command station. This is where you:
        - **Type or pick stock symbols** (like `SPY` or `AAPL`).
        - **Turn chart tools ON or OFF** using simple checkboxes.
        - **Upload your own list** of favorite stock nicknames.
        """)
    with col_g2:
        st.success("""
        ### 👉 2. The Main Window ("The Display Window")
        This is the large right side of your screen where your chart appears.
        - **Price Candles / Lines**: Shows daily price movements.
        - **Technical Indicators**: Moving Averages, Bollinger Bands, RSI, and MACD.
        - **Pattern Markers**: Pinned markers (`LS`, `H`, `RS`, `DT`, `DB`) showing strict technical patterns.
        """)
        
    st.markdown("---")
    st.subheader("🪜 Easy 4-Step Instructions")
    
    st.markdown("""
    #### **Step 1: Choose How You Want to Select Stocks**
    Look at the left panel under **Data Input & Settings**:
    * **Ticker Lookup**: Type a single stock nickname (e.g., `SPY`, `AAPL`, `NVDA`) and pick a date range (e.g., `1 Year`).
    * **Upload Symbol List**: Have a text file or CSV with your favorite stocks? Upload it to browse them in a dropdown menu.
    * **Paste Stock Symbols**: Paste a comma-separated list of stock nicknames directly.
    """)
    
    st.markdown("""
    #### **Step 2: Choose Your Chart Style & Indicators**
    Under **Chart & Technical Indicator Controls**:
    * **Price Style**: Choose between **Candlesticks** (green/red bars) or a clean **Line Chart**.
    * **Moving Averages**: Check **20 SMA** (short-term trend), **50 SMA** (medium-term trend), or **200 SMA** (long-term baseline).
    * **Bollinger Bands**: Adds upper and lower volatility bands around price action.
    * **Subplots**: Toggle **Volume**, **RSI (14)**, or **MACD (12, 26, 9)** subplots below the price chart.
    """)

    st.markdown("""
    #### **Step 3: Strict Geometric Pattern Recognition**
    Enable **Strict Pattern Recognition** to automatically detect classical technical formations.
    The system enforces strict ratio rules (e.g., Head must be >1.5% higher than shoulders, shoulders symmetric within 4%) to eliminate false calls:
    * **LS** = Left Shoulder (first peak before a rally)
    * **H** = Head (highest peak in the middle)
    * **RS** = Right Shoulder (third peak showing buying momentum is weakening)
    * **DT1 / DT2** = Double Top (two peaks at the same level)
    * **DB1 / DB2** = Double Bottom (two floor troughs at the same level)
    """)

    # --- REMARKED OUT ASCII DIAGRAM OF TECHNICAL PATTERNS ---
    # As requested, the ASCII diagram of technical patterns is commented out below:
    #
    #                   [ H ]  <-- HEAD (Highest Peak)
    #                  /     \
    #   [ LS ] -------/-------\------- [ RS ]  <-- SHOULDERS (Symmetrical Peaks)
    #  (Left Shoulder)           (Right Shoulder)
    #   
    #  =======================================  <-- DASHED NECKLINE (Support Line)
    #
    #  Double Top:    [ DT1 ]       [ DT2 ]     (Two Resistance Peaks)
    #  Double Bottom: [ DB1 ]       [ DB2 ]     (Two Support Floors)

    st.markdown("""
    #### **Step 4: View Technical Metrics & Data Table**
    Below the main chart, you'll find summary cards for the latest closing price, day high/low, and moving average values, plus an expandable raw data table.
    """)

    st.success("👉 **Ready to begin?** Click **'📊 Interactive Stock Charting Studio'** in the left sidebar to open your live chart!")

# === VIEW 2: INTERACTIVE STOCK CHARTING STUDIO ===
else:
    st.subheader("⚙️ Data Input & Settings")

    data_source = st.sidebar.radio(
        "Select Input Method",
        ["Ticker Lookup (yfinance)", "Upload Stock Symbol List (CSV/TXT)", "Paste Stock Symbols", "Demo Stock Data"]
    )

    @st.cache_data
    def get_sample_ohlcv(days=250, symbol="SPY"):
        dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
        np.random.seed(42)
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
        """Fetches live stock data directly via yfinance without caching."""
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

    df_stock = None
    ticker_symbol = "SPY"

    if data_source == "Ticker Lookup (yfinance)":
        col_t1, col_t2 = st.sidebar.columns(2)
        with col_t1:
            ticker_input = st.sidebar.text_input("Ticker Symbol", value="SPY").upper()
        with col_t2:
            timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)
        
        days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
        num_days = days_map[timeframe]
        ticker_symbol = ticker_input
        df_stock = fetch_live_stock_data(ticker_input, num_days)

    elif data_source == "Upload Stock Symbol List (CSV/TXT)":
        uploaded_file = st.sidebar.file_uploader("Upload Tickers File (.csv, .txt)", type=["csv", "txt"])
        timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years"], index=2)
        num_days = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500}[timeframe]
        
        if uploaded_file is not None:
            content = uploaded_file.read().decode('utf-8')
            tickers = [t.strip().upper() for t in content.replace(',', '\n').splitlines() if t.strip()]
            tickers = list(dict.fromkeys(tickers))
            if tickers:
                selected_ticker = st.sidebar.selectbox("Select Ticker from Uploaded File", tickers)
                ticker_symbol = selected_ticker
                df_stock = fetch_live_stock_data(selected_ticker, num_days)
            else:
                st.sidebar.error("No valid ticker symbols found in uploaded file.")
                df_stock = get_sample_ohlcv(num_days, "SPY")
        else:
            st.sidebar.info("Upload a text/CSV file containing stock symbols (e.g., SPY, QQQ, AAPL).")
            df_stock = get_sample_ohlcv(num_days, "SPY")

    elif data_source == "Paste Stock Symbols":
        pasted_text = st.sidebar.text_area("Paste Tickers (comma or newline separated)", value="SPY, QQQ, AAPL, NVDA", height=100)
        timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year"], index=2)
        num_days = {"3 Months": 65, "6 Months": 125, "1 Year": 250}[timeframe]
        
        tickers = [t.strip().upper() for t in pasted_text.replace(',', '\n').splitlines() if t.strip()]
        tickers = list(dict.fromkeys(tickers))
        if tickers:
            selected_ticker = st.sidebar.selectbox("Select Ticker", tickers)
            ticker_symbol = selected_ticker
            df_stock = fetch_live_stock_data(selected_ticker, num_days)
        else:
            df_stock = get_sample_ohlcv(250, "SPY")

    else:
        df_stock = get_sample_ohlcv(250, "SPY")
        ticker_symbol = "SPY"

    # Template Download Section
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

    # --- INDICATOR CONTROLS ---
    st.sidebar.markdown("---")
    st.sidebar.header("🎯 Chart & Technical Indicator Controls")

    chart_style = st.sidebar.radio("Chart Type", ["Candlesticks", "Line Chart (Close Price)"], index=0)

    selected_mas = st.sidebar.multiselect(
        "Moving Averages",
        ["20 SMA (Short-term)", "50 SMA (Medium-term)", "200 SMA (Long-term)"],
        default=[]
    )

    show_bb = st.sidebar.checkbox("Show Bollinger Bands (20 SMA, 2 StdDev)", value=False)
    show_sr_levels = st.sidebar.checkbox("Show Support & Resistance Lines", value=False)
    show_strict_patterns = st.sidebar.checkbox("Show Strict Pattern Annotations", value=False)

    st.sidebar.markdown("---")
    st.sidebar.subheader("📉 Subplot Options")
    show_volume = st.sidebar.checkbox("Show Volume Subplot", value=False)
    show_rsi = st.sidebar.checkbox("Show RSI Subplot (14-period)", value=False)
    show_macd = st.sidebar.checkbox("Show MACD Subplot (12, 26, 9)", value=False)

    # Resolve full name
    full_company_name = get_company_name(ticker_symbol)

    # Header & Quick Refresher
    st.title(f"📈 {full_company_name}")
    
    with st.expander("❓ Need Help? Click here for a quick refresher on controls"):
        st.markdown("""
        * **Clean Start**: All overlays start OFF so your chart is clean. Use the left panel to turn on Moving Averages, Bollinger Bands, or Pattern Markers.
        * **Strict Patterns**: Turn on **Show Strict Pattern Annotations** to view mathematically verified `LS` (Left Shoulder), `H` (Head), `RS` (Right Shoulder), `DT` (Double Top), and `DB` (Double Bottom) markers.
        * **Subplots**: Enable **Volume**, **RSI**, or **MACD** below the main chart using sidebar checkboxes.
        """)

    # --- STRICT GEOMETRIC PATTERN ENGINE ---
    def detect_strict_patterns(df):
        patterns = []
        if len(df) < 40:
            return patterns

        highs = df['High'].values
        lows = df['Low'].values
        dates = df['Date'].values

        peak_indices, _ = find_peaks(highs, distance=8, prominence=highs.mean() * 0.012)
        trough_indices, _ = find_peaks(-lows, distance=8, prominence=lows.mean() * 0.012)

        # Head & Shoulders Top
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

        # Inverse Head & Shoulders Bottom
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

        # Double Top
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

        # Double Bottom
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

    # --- RENDERING ENGINE ---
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

            # Technical Calculations
            df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
            df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
            df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()
            
            std20 = df_stock['Close'].rolling(20).std()
            df_stock['BB_Upper'] = df_stock['SMA20'] + (2 * std20)
            df_stock['BB_Lower'] = df_stock['SMA20'] - (2 * std20)
            
            delta = df_stock['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 1e-9)
            df_stock['RSI'] = 100 - (100 / (1 + rs))
            
            ema12 = df_stock['Close'].ewm(span=12, adjust=False).mean()
            ema26 = df_stock['Close'].ewm(span=26, adjust=False).mean()
            df_stock['MACD'] = ema12 - ema26
            df_stock['MACD_Signal'] = df_stock['MACD'].ewm(span=9, adjust=False).mean()
            df_stock['MACD_Hist'] = df_stock['MACD'] - df_stock['MACD_Signal']

            # Subplots Config
            subplots_config = [("price", f"{full_company_name} - Price Chart")]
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
                    x=df_stock['Date'], open=df_stock['Open'], high=df_stock['High'],
                    low=df_stock['Low'], close=df_stock['Close'],
                    increasing_line_color='#26A69A', increasing_fillcolor='#26A69A',
                    decreasing_line_color='#EF5350', decreasing_fillcolor='#EF5350',
                    name="Candlesticks"
                ), row=1, col=1)
            else:
                fig.add_trace(go.Scatter(
                    x=df_stock['Date'], y=df_stock['Close'],
                    line=dict(color='#1A237E', width=2.5), name="Close Price"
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
            if "20 SMA (Short-term)" in selected_mas:
                fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA20'], line=dict(color='#FF9800', width=2.5), name="20 SMA"), row=1, col=1)
            if "50 SMA (Medium-term)" in selected_mas:
                fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA50'], line=dict(color='#2196F3', width=2.5), name="50 SMA"), row=1, col=1)
            if "200 SMA (Long-term)" in selected_mas:
                fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA200'], line=dict(color='#9C27B0', width=3.0), name="200 SMA"), row=1, col=1)

            # Support & Resistance Lines
            if show_sr_levels and len(df_stock) >= 30:
                recent_high = df_stock['High'].tail(60).max()
                recent_low = df_stock['Low'].tail(60).min()
                fig.add_hline(y=recent_high, line_dash="dash", line_color="#D32F2F", line_width=1.5,
                              annotation_text=f"Resistance (${recent_high:.2f})", annotation_position="top right", row=1, col=1)
                fig.add_hline(y=recent_low, line_dash="dash", line_color="#388E3C", line_width=1.5,
                              annotation_text=f"Support (${recent_low:.2f})", annotation_position="bottom right", row=1, col=1)

            # Strict Pattern Annotations
            detected_patterns = []
            if show_strict_patterns:
                detected_patterns = detect_strict_patterns(df_stock)
                
                for pat in detected_patterns:
                    pt_color = "#D32F2F" if "Top" in pat['type'] or "Head & Shoulders Top" in pat['type'] else "#388E3C"
                    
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
                    
                    if 'neckline' in pat:
                        (n_d1, n_v1), (n_d2, n_v2) = pat['neckline']
                        fig.add_trace(go.Scatter(
                            x=[n_d1, n_d2], y=[n_v1, n_v2],
                            mode='lines+text',
                            line=dict(color=pt_color, width=1.5, dash='dashdot'),
                            name=f"{pat['type']} Neckline",
                            text=["", f"<b>{pat['type']} Neckline</b>"],
                            textposition="top right"
                        ), row=1, col=1)

            # Render Subplots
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

            # Strict Pattern Status
            if show_strict_patterns:
                if detected_patterns:
                    pat_names = ", ".join([p['type'] for p in detected_patterns])
                    st.success(f"🎯 **Strict Patterns Verified**: Detected **{pat_names}** meeting strict geometric ratio criteria.")
                else:
                    st.info("ℹ️ **Strict Pattern Engine**: No classic patterns (Head & Shoulders / Double Top / Double Bottom) in this timeframe met strict ratio criteria. (No false/loose approximations applied).")

            # Metric Cards
            latest = df_stock.iloc[-1]
            prev = df_stock.iloc[-2] if len(df_stock) > 1 else latest
            change = latest['Close'] - prev['Close']
            pct_change = (change / prev['Close']) * 100

            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Latest Close", f"${latest['Close']:.2f}", f"{change:+.2f} ({pct_change:+.2f}%)")
            m2.metric("Day High / Low", f"${latest['High']:.2f} / ${latest['Low']:.2f}")
            m3.metric("20 SMA", f"${latest['SMA20']:.2f}" if pd.notnull(latest['SMA20']) else "N/A")
            m4.metric("50 SMA", f"${latest['SMA50']:.2f}" if pd.notnull(latest['SMA50']) else "N/A")
            m5.metric("RSI (14)", f"{latest['RSI']:.1f}" if pd.notnull(latest['RSI']) else "N/A")

            st.markdown("---")
            with st.expander("📄 View Parsed Stock Dataset Table"):
                st.dataframe(df_stock[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI']], use_container_width=True)
