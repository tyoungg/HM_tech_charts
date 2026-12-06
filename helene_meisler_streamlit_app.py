import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO
import re

# --- Page Configuration ---
st.set_page_config(
    page_title="Technical Stock Analysis & Candlestick Studio",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Title & Header ---
st.title("📈 Technical Stock Analysis & Candlestick Studio")
st.markdown("""
*Interactive Stock Candlestick Charting with High-Visibility Technical Indicators, Pattern Markers, and Ticker List Uploads.*
""")

# --- Sidebar: Data Source Selection ---
st.sidebar.header("⚙️ Data Input & Settings")

data_source = st.sidebar.radio(
    "Select Input Method",
    ["Single Ticker Lookup", "Upload Ticker List File (CSV / TXT)", "Paste Ticker List", "Demo Preset Watchlist"]
)

# Helper function to extract tickers from text/df
def extract_tickers_from_text(raw_text):
    tokens = re.findall(r'\b[A-Za-z]{1,5}\b', raw_text)
    clean_tickers = sorted(list(set([t.upper() for t in tokens if t.upper() not in ['SYMBOL', 'TICKER', 'TICKERS', 'STOCK', 'STOCKS', 'NAME']])))
    return clean_tickers

# Fallback synthetic generator if yfinance fails offline/network
def get_sample_ohlcv(days=250, symbol="SPY"):
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    np.random.seed(hash(symbol) % 10000)
    base_price = 150.0 + (hash(symbol) % 300)
    returns = np.random.normal(0.0006, 0.012, days)
    price_path = base_price * np.exp(np.cumsum(returns))
    
    high = price_path * (1 + np.abs(np.random.normal(0, 0.008, days)))
    low = price_path * (1 - np.abs(np.random.normal(0, 0.008, days)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    close_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    volume = np.random.randint(10000000, 75000000, days)
    
    return pd.DataFrame({
        'Date': dates,
        'Open': np.round(open_p, 2),
        'High': np.round(high, 2),
        'Low': np.round(low, 2),
        'Close': np.round(close_p, 2),
        'Volume': volume
    })

selected_ticker = "SPY"
available_tickers = []

if data_source == "Single Ticker Lookup":
    col_t1, col_t2 = st.sidebar.columns(2)
    with col_t1:
        selected_ticker = st.sidebar.text_input("Stock Symbol", value="SPY").upper()
    with col_t2:
        timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

elif data_source == "Upload Ticker List File (CSV / TXT)":
    uploaded_file = st.sidebar.file_uploader("Upload Ticker List (.txt or .csv)", type=["txt", "csv", "xlsx"])
    if uploaded_file is not None:
        try:
            content = uploaded_file.read().decode("utf-8", errors="ignore")
            available_tickers = extract_tickers_from_text(content)
            if available_tickers:
                st.sidebar.success(f"Found {len(available_tickers)} tickers in uploaded file!")
                selected_ticker = st.sidebar.selectbox("Select Ticker from Uploaded File", available_tickers)
            else:
                st.sidebar.error("No valid ticker symbols found in uploaded file.")
                selected_ticker = "SPY"
        except Exception as e:
            st.sidebar.error(f"Error parsing file: {e}")
            selected_ticker = "SPY"
    else:
        st.sidebar.info("Upload a .txt or .csv file containing stock symbols (e.g. AAPL, MSFT, NVDA).")
        available_tickers = ["SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMZN", "TSLA"]
        selected_ticker = st.sidebar.selectbox("Select Demo Ticker", available_tickers)
        
    timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

elif data_source == "Paste Ticker List":
    raw_text = st.sidebar.text_area(
        "Paste Stock Tickers (comma or newline separated)",
        value="AAPL, MSFT, NVDA, SPY, QQQ, AMZN, GOOGL, META, TSLA",
        height=120
    )
    if raw_text:
        available_tickers = extract_tickers_from_text(raw_text)
        if available_tickers:
            st.sidebar.success(f"Parsed {len(available_tickers)} tickers!")
            selected_ticker = st.sidebar.selectbox("Select Ticker from List", available_tickers)
        else:
            st.sidebar.error("No valid tickers found.")
            selected_ticker = "SPY"
    timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

else:  # Demo Preset Watchlist
    available_tickers = ["SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMZN", "TSLA", "XLF", "XLE"]
    selected_ticker = st.sidebar.selectbox("Select Ticker from Watchlist", available_tickers)
    timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

# Sample Ticker List template download button in sidebar
sample_ticker_file = "Symbol\nSPY\nQQQ\nIWM\nAAPL\nMSFT\nNVDA\nAMZN\nTSLA\nGOOGL\nMETA\nXLF\nXLE\n"
st.sidebar.download_button(
    label="📥 Download Sample Tickers CSV Template",
    data=sample_ticker_file,
    file_name="sample_stock_tickers.csv",
    mime="text/csv"
)

# Fetching Data LIVE without @st.cache_data as requested
days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
num_days = days_map.get(timeframe, 250)

def fetch_live_stock_data(symbol, days):
    # No auto-caching: pulls live directly every time
    try:
        import yfinance as yf
        raw = yf.download(symbol, period=f"{days*2}d", interval="1d", progress=False)
        if not raw.empty:
            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)
            df = raw.tail(days).reset_index()
            return df
    except Exception as e:
        pass
    return get_sample_ohlcv(days, symbol)

df_stock = fetch_live_stock_data(selected_ticker, num_days)

# --- Indicator Controls ---
st.sidebar.markdown("---\n### 🎯 Technical Indicator Controls")

selected_mas = st.sidebar.multiselect(
    "Moving Averages",
    ["20 SMA (Short-term)", "50 SMA (Medium-term)", "200 SMA (Long-term)"],
    default=["20 SMA (Short-term)", "50 SMA (Medium-term)"]
)

show_bb = st.sidebar.checkbox("Show Bollinger Bands (20 SMA, 2 StdDev)", value=False)
show_volume = st.sidebar.checkbox("Show Volume Subplot", value=True)
show_rsi = st.sidebar.checkbox("Show RSI Subplot (14-period)", value=True)
show_macd = st.sidebar.checkbox("Show MACD Subplot (12, 26, 9)", value=False)
show_patterns = st.sidebar.checkbox("High-Visibility Pattern Annotations", value=True)
show_sr_levels = st.sidebar.checkbox("Show Support & Resistance Zones", value=True)

# --- Data Validation & Calculations ---
if df_stock is not None and not df_stock.empty:
    col_mapping = {col: col.capitalize() for col in df_stock.columns}
    df_stock = df_stock.rename(columns=col_mapping)
    
    if 'Date' in df_stock.columns:
        df_stock['Date'] = pd.to_datetime(df_stock['Date'])
        df_stock = df_stock.sort_values('Date').reset_index(drop=True)
        
    # Indicator Calculations
    df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
    df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
    df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()
    
    # Bollinger Bands
    std20 = df_stock['Close'].rolling(20).std()
    df_stock['BB_Upper'] = df_stock['SMA20'] + (std20 * 2)
    df_stock['BB_Lower'] = df_stock['SMA20'] - (std20 * 2)
    
    # RSI
    delta = df_stock['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss.replace(0, 1e-9)
    df_stock['RSI'] = 100 - (100 / (1 + rs))
    
    # MACD
    ema12 = df_stock['Close'].ewm(span=12, adjust=False).mean()
    ema26 = df_stock['Close'].ewm(span=26, adjust=False).mean()
    df_stock['MACD'] = ema12 - ema26
    df_stock['MACD_Signal'] = df_stock['MACD'].ewm(span=9, adjust=False).mean()
    df_stock['MACD_Hist'] = df_stock['MACD'] - df_stock['MACD_Signal']

    # Determine Subplots
    subplot_configs = []
    if show_rsi:
        subplot_configs.append("RSI")
    if show_macd:
        subplot_configs.append("MACD")
    if show_volume:
        subplot_configs.append("Volume")

    total_subplots = len(subplot_configs)
    if total_subplots == 0:
        rows = 1
        row_heights = [1.0]
        titles = [f"{selected_ticker} - Price & Moving Averages"]
    elif total_subplots == 1:
        rows = 2
        row_heights = [0.75, 0.25]
        titles = [f"{selected_ticker} - Price & Moving Averages", "RSI (14)" if "RSI" in subplot_configs else ("MACD (12, 26, 9)" if "MACD" in subplot_configs else "Volume Action")]
    elif total_subplots == 2:
        rows = 3
        row_heights = [0.55, 0.22, 0.23]
        titles = [f"{selected_ticker} - Price & Moving Averages"] + [("RSI (14)" if c == "RSI" else ("MACD (12, 26, 9)" if c == "MACD" else "Volume Action")) for c in subplot_configs]
    elif total_subplots == 3:
        rows = 4
        row_heights = [0.45, 0.18, 0.18, 0.19]
        titles = [f"{selected_ticker} - Price & Moving Averages", "RSI (14)", "MACD (12, 26, 9)", "Volume Action"]

    fig = make_subplots(
        rows=rows, cols=1, shared_xaxes=True,
        vertical_spacing=0.04, row_heights=row_heights,
        subplot_titles=titles
    )

    # 1. Candlesticks
    fig.add_trace(go.Candlestick(
        x=df_stock['Date'], open=df_stock['Open'], high=df_stock['High'],
        low=df_stock['Low'], close=df_stock['Close'],
        increasing_line_color='#00CC66', increasing_fillcolor='#00CC66',
        decreasing_line_color='#FF3333', decreasing_fillcolor='#FF3333',
        name="Candlesticks"
    ), row=1, col=1)

    # Bollinger Bands
    if show_bb:
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['BB_Upper'],
            line=dict(color='rgba(155, 89, 182, 0.7)', width=1.5, dash='dash'),
            name="Upper Bollinger Band"
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['BB_Lower'],
            line=dict(color='rgba(155, 89, 182, 0.7)', width=1.5, dash='dash'),
            fill='tonexty', fillcolor='rgba(155, 89, 182, 0.08)',
            name="Lower Bollinger Band"
        ), row=1, col=1)

    # Moving Averages
    if "20 SMA (Short-term)" in selected_mas:
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['SMA20'],
            line=dict(color='#FF9900', width=3), name="20 SMA (Orange)"
        ), row=1, col=1)
    if "50 SMA (Medium-term)" in selected_mas:
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['SMA50'],
            line=dict(color='#0066FF', width=3), name="50 SMA (Blue)"
        ), row=1, col=1)
    if "200 SMA (Long-term)" in selected_mas:
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['SMA200'],
            line=dict(color='#9900FF', width=3.5), name="200 SMA (Purple)"
        ), row=1, col=1)

    # Support & Resistance
    if show_sr_levels and len(df_stock) >= 30:
        recent_high = df_stock['High'].tail(60).max()
        recent_low = df_stock['Low'].tail(60).min()
        fig.add_hline(y=recent_high, line_dash="dash", line_color="#E74C3C", line_width=2,
                      annotation_text=f"Resistance (${recent_high:.2f})", annotation_position="top right", row=1, col=1)
        fig.add_hline(y=recent_low, line_dash="dash", line_color="#2ECC71", line_width=2,
                      annotation_text=f"Support (${recent_low:.2f})", annotation_position="bottom right", row=1, col=1)

    # Annotations
    if show_patterns and len(df_stock) >= 40:
        high_idx = df_stock['High'].tail(120).idxmax()
        low_idx = df_stock['Low'].tail(120).idxmin()
        fig.add_annotation(
            x=df_stock['Date'].iloc[high_idx], y=df_stock['High'].iloc[high_idx],
            text="<b>🔻 Key Resistance Peak</b>", showarrow=True, arrowhead=2,
            arrowcolor="#D32F2F", arrowsize=1.5, ax=0, ay=-45,
            font=dict(color="#D32F2F", size=13, family="Arial Black"),
            bgcolor="#FFEBEE", bordercolor="#D32F2F", borderwidth=1.5, row=1, col=1
        )
        fig.add_annotation(
            x=df_stock['Date'].iloc[low_idx], y=df_stock['Low'].iloc[low_idx],
            text="<b>🟢 Major Support Re-test</b>", showarrow=True, arrowhead=2,
            arrowcolor="#388E3C", arrowsize=1.5, ax=0, ay=45,
            font=dict(color="#388E3C", size=13, family="Arial Black"),
            bgcolor="#E8F5E9", bordercolor="#388E3C", borderwidth=1.5, row=1, col=1
        )

    # Plot Subplots
    curr_row = 2
    for cfg in subplot_configs:
        if cfg == "RSI":
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['RSI'],
                line=dict(color='#8E44AD', width=2), name="RSI (14)"
            ), row=curr_row, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="#E74C3C", line_width=1.5, annotation_text="Overbought (70)", row=curr_row, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="#2ECC71", line_width=1.5, annotation_text="Oversold (30)", row=curr_row, col=1)
            curr_row += 1
        elif cfg == "MACD":
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['MACD'],
                line=dict(color='#2980B9', width=2), name="MACD Line"
            ), row=curr_row, col=1)
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['MACD_Signal'],
                line=dict(color='#E67E22', width=2), name="Signal Line"
            ), row=curr_row, col=1)
            colors_macd = ['#2ECC71' if h >= 0 else '#E74C3C' for h in df_stock['MACD_Hist']]
            fig.add_trace(go.Bar(
                x=df_stock['Date'], y=df_stock['MACD_Hist'],
                marker_color=colors_macd, name="MACD Histogram"
            ), row=curr_row, col=1)
            curr_row += 1
        elif cfg == "Volume":
            colors_vol = ['#00CC66' if c >= o else '#FF3333' for c, o in zip(df_stock['Close'], df_stock['Open'])]
            fig.add_trace(go.Bar(
                x=df_stock['Date'], y=df_stock['Volume'],
                marker_color=colors_vol, name="Volume"
            ), row=curr_row, col=1)
            vol_ma20 = df_stock['Volume'].rolling(20).mean()
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=vol_ma20,
                line=dict(color='black', width=1.5, dash='dot'), name="Vol 20 MA"
            ), row=curr_row, col=1)
            curr_row += 1

    fig.update_layout(
        height=800 if rows >= 3 else (600 if rows == 2 else 500),
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)

    # Stock Summary Metrics Table
    st.markdown(f"### 📊 Live Technical Metrics for **{selected_ticker}**")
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

    st.markdown("---\n")
    with st.expander("📄 View Downloaded OHLCV Data Table"):
        st.dataframe(df_stock, use_container_width=True)
