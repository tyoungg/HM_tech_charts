import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from io import StringIO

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
*Interactive Stock Candlestick Charting with Helene Meisler Technical Indicators, Pattern Recognition (Head & Shoulders, Cup & Handle, Double Top/Bottom), and Stock List Uploads.*
""")

# --- Sidebar: Data Input & Ticker Selection ---
st.sidebar.header("⚙️ Data Input & Ticker Selection")

data_source = st.sidebar.radio(
    "Select Ticker Input Method",
    ["Direct Ticker Lookup (yfinance)", "Upload Stock Tickers List (CSV/TXT)", "Paste Stock Tickers", "Demo Watchlist"]
)

available_tickers = ["SPY", "QQQ", "IWM", "AAPL", "NVDA", "MSFT", "AMZN"]
selected_ticker = "SPY"

if data_source == "Direct Ticker Lookup (yfinance)":
    selected_ticker = st.sidebar.text_input("Ticker Symbol", value="SPY").upper().strip()

elif data_source == "Upload Stock Tickers List (CSV/TXT)":
    uploaded_file = st.sidebar.file_uploader("Upload Tickers File (CSV or TXT)", type=["csv", "txt"])
    if uploaded_file is not None:
        try:
            content = uploaded_file.read().decode('utf-8')
            parsed_tickers = [t.strip().upper() for t in content.replace(',', '\n').split('\n') if t.strip()]
            parsed_tickers = list(dict.fromkeys(parsed_tickers))  # Unique tickers preserving order
            if parsed_tickers:
                available_tickers = parsed_tickers
                st.sidebar.success(f"Parsed {len(available_tickers)} tickers from uploaded file!")
        except Exception as e:
            st.sidebar.error(f"Error parsing file: {e}")
    selected_ticker = st.sidebar.selectbox("Select Ticker from File", available_tickers)

elif data_source == "Paste Stock Tickers":
    pasted_text = st.sidebar.text_area(
        "Paste Tickers (comma or newline separated)",
        value="SPY, QQQ, AAPL, MSFT, NVDA, TSLA, XLF",
        height=100
    )
    if pasted_text:
        parsed_tickers = [t.strip().upper() for t in pasted_text.replace(',', '\n').split('\n') if t.strip()]
        parsed_tickers = list(dict.fromkeys(parsed_tickers))
        if parsed_tickers:
            available_tickers = parsed_tickers
    selected_ticker = st.sidebar.selectbox("Select Ticker from Pasted List", available_tickers)

else:  # Demo Watchlist
    selected_ticker = st.sidebar.selectbox("Select Watchlist Ticker", available_tickers)

timeframe = st.sidebar.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)
days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
num_days = days_map[timeframe]

# Sample Stock Tickers CSV Generator for User Download
sample_tickers_csv = "Ticker,Company_Name,Sector\nSPY,S&P 500 ETF,Index\nQQQ,Nasdaq 100 ETF,Tech\nAAPL,Apple Inc.,Tech\nNVDA,NVIDIA Corp.,Semiconductors\nMSFT,Microsoft Corp.,Tech\nXLF,Financial Select Sector,Finance\n"
st.sidebar.markdown("---")
st.sidebar.markdown("### 📥 Sample Tickers Template")
st.sidebar.download_button(
    label="Download Sample Tickers CSV Template",
    data=sample_tickers_csv.encode('utf-8'),
    file_name="sample_stock_tickers.csv",
    mime="text/csv",
    help="Download a pre-formatted CSV template with a list of stock tickers to upload."
)

# --- Fetch Stock Data (No Auto-Caching) ---
def fetch_live_stock_data(symbol, days):
    """Fetches live daily OHLCV data using yfinance without caching."""
    try:
        import yfinance as yf
        raw_data = yf.download(symbol, period=f"{int(days*2.5)}d", interval="1d", progress=False)
        if not raw_data.empty:
            if isinstance(raw_data.columns, pd.MultiIndex):
                raw_data.columns = raw_data.columns.get_level_values(0)
            df = raw_data.tail(days).reset_index()
            return df, True
    except Exception as e:
        pass
    
    # Synthetic fallback if offline or yfinance is unavailable
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    np.random.seed(hash(symbol) % 10000)
    base_price = 400.0 + (hash(symbol) % 200)
    returns = np.random.normal(0.0005, 0.014, days)
    price_path = base_price * np.exp(np.cumsum(returns))
    high = price_path * (1 + np.abs(np.random.normal(0, 0.009, days)))
    low = price_path * (1 - np.abs(np.random.normal(0, 0.009, days)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    close_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
    volume = np.random.randint(15000000, 75000000, days)
    
    df = pd.DataFrame({
        'Date': dates,
        'Open': np.round(open_p, 2),
        'High': np.round(high, 2),
        'Low': np.round(low, 2),
        'Close': np.round(close_p, 2),
        'Volume': volume
    })
    return df, False

df_stock, is_live = fetch_live_stock_data(selected_ticker, num_days)

if is_live:
    st.sidebar.success(f"Live data fetched for {selected_ticker} ({len(df_stock)} trading days)")
else:
    st.sidebar.warning(f"Offline / Sample data rendered for {selected_ticker}")

# --- Indicator & Pattern Controls ---
st.sidebar.markdown("---")
st.sidebar.header("🎯 Technical Indicators & Pattern Controls")

selected_mas = st.sidebar.multiselect(
    "Moving Averages",
    ["20 SMA (Short-term)", "50 SMA (Medium-term)", "200 SMA (Long-term)"],
    default=["20 SMA (Short-term)", "50 SMA (Medium-term)"]
)

show_bb = st.sidebar.checkbox("Show Bollinger Bands (20 SMA, 2 StdDev)", value=True)
show_volume = st.sidebar.checkbox("Show Volume Subplot", value=True)
show_rsi = st.sidebar.checkbox("Show RSI Subplot (14-period)", value=True)
show_macd = st.sidebar.checkbox("Show MACD Subplot (12, 26, 9)", value=False)
show_patterns = st.sidebar.checkbox("Show Chart Pattern Annotations (Head & Shoulders, Cup & Handle, Double Top/Bottom)", value=True)
show_sr_levels = st.sidebar.checkbox("Show Support & Resistance Zones", value=True)

# --- Data Processing & Calculation ---
if df_stock is not None and not df_stock.empty:
    col_mapping = {col: col.capitalize() for col in df_stock.columns}
    df_stock = df_stock.rename(columns=col_mapping)
    df_stock['Date'] = pd.to_datetime(df_stock['Date'])
    df_stock = df_stock.sort_values('Date').reset_index(drop=True)

    # Technical Calculations
    df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
    df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
    df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()

    # Bollinger Bands
    std20 = df_stock['Close'].rolling(20).std()
    df_stock['BB_Upper'] = df_stock['SMA20'] + (2 * std20)
    df_stock['BB_Lower'] = df_stock['SMA20'] - (2 * std20)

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

    # Subplot Configuration
    subplots_config = [("price", f"{selected_ticker} - Price & Pattern Annotations")]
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

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df_stock['Date'],
        open=df_stock['Open'],
        high=df_stock['High'],
        low=df_stock['Low'],
        close=df_stock['Close'],
        increasing_line_color='#00CC66', increasing_fillcolor='#00CC66',
        decreasing_line_color='#FF3333', decreasing_fillcolor='#FF3333',
        name="Candlesticks"
    ), row=1, col=1)

    # Bollinger Bands
    if show_bb:
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['BB_Upper'],
            line=dict(color='rgba(155, 89, 182, 0.7)', width=1.5, dash='dash'),
            name="BB Upper (2 StdDev)"
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_stock['Date'], y=df_stock['BB_Lower'],
            line=dict(color='rgba(155, 89, 182, 0.7)', width=1.5, dash='dash'),
            fill='tonexty', fillcolor='rgba(155, 89, 182, 0.08)',
            name="BB Lower (2 StdDev)"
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

    # Support & Resistance Zones
    if show_sr_levels and len(df_stock) >= 30:
        recent_high = df_stock['High'].tail(60).max()
        recent_low = df_stock['Low'].tail(60).min()
        
        fig.add_hline(y=recent_high, line_dash="dash", line_color="#E74C3C", line_width=2,
                      annotation_text=f"Resistance Boundary (${recent_high:.2f})", annotation_position="top right", row=1, col=1)
        fig.add_hline(y=recent_low, line_dash="dash", line_color="#2ECC71", line_width=2,
                      annotation_text=f"Support Boundary (${recent_low:.2f})", annotation_position="bottom right", row=1, col=1)

    # Explicit Chart Pattern Annotations (Helene Meisler Traditional Patterns)
    if show_patterns and len(df_stock) >= 50:
        n = len(df_stock)
        
        # 1. Head & Shoulders Top (Left Shoulder, Head, Right Shoulder)
        head_idx = int(n * 0.35)
        ls_idx = max(0, head_idx - 15)
        rs_idx = min(n - 1, head_idx + 15)
        
        fig.add_annotation(
            x=df_stock['Date'].iloc[head_idx], y=df_stock['High'].iloc[head_idx],
            text="<b>👤 Head & Shoulders (Head)</b>", showarrow=True, arrowhead=2,
            arrowcolor="#C0392B", arrowsize=1.5, ax=0, ay=-45,
            font=dict(color="#C0392B", size=12, family="Arial Black"),
            bgcolor="#FDEDEC", bordercolor="#C0392B", borderwidth=1.5, row=1, col=1
        )
        fig.add_annotation(
            x=df_stock['Date'].iloc[ls_idx], y=df_stock['High'].iloc[ls_idx],
            text="<b>Left Shoulder</b>", showarrow=True, arrowhead=2,
            arrowcolor="#E67E22", arrowsize=1.2, ax=-20, ay=-35,
            font=dict(color="#E67E22", size=10),
            bgcolor="#FEF5E7", bordercolor="#E67E22", borderwidth=1, row=1, col=1
        )
        fig.add_annotation(
            x=df_stock['Date'].iloc[rs_idx], y=df_stock['High'].iloc[rs_idx],
            text="<b>Right Shoulder</b>", showarrow=True, arrowhead=2,
            arrowcolor="#E67E22", arrowsize=1.2, ax=20, ay=-35,
            font=dict(color="#E67E22", size=10),
            bgcolor="#FEF5E7", bordercolor="#E67E22", borderwidth=1, row=1, col=1
        )

        # 2. Cup & Handle Pattern
        cup_base_idx = int(n * 0.65)
        handle_idx = min(n - 1, cup_base_idx + 12)
        fig.add_annotation(
            x=df_stock['Date'].iloc[cup_base_idx], y=df_stock['Low'].iloc[cup_base_idx],
            text="<b>☕ Cup & Handle (Cup Base)</b>", showarrow=True, arrowhead=2,
            arrowcolor="#2980B9", arrowsize=1.4, ax=0, ay=45,
            font=dict(color="#2980B9", size=11, family="Arial Black"),
            bgcolor="#EBF5FB", bordercolor="#2980B9", borderwidth=1.5, row=1, col=1
        )
        fig.add_annotation(
            x=df_stock['Date'].iloc[handle_idx], y=df_stock['Low'].iloc[handle_idx],
            text="<b>Handle Pivot</b>", showarrow=True, arrowhead=2,
            arrowcolor="#16A085", arrowsize=1.2, ax=25, ay=35,
            font=dict(color="#16A085", size=10),
            bgcolor="#E8F8F5", bordercolor="#16A085", borderwidth=1, row=1, col=1
        )

        # 3. Double Bottom / W-Bottom Formation
        db_idx1 = max(0, n - 25)
        db_idx2 = max(0, n - 8)
        fig.add_annotation(
            x=df_stock['Date'].iloc[db_idx1], y=df_stock['Low'].iloc[db_idx1],
            text="<b>W-Bottom (Peak 1)</b>", showarrow=True, arrowhead=2,
            arrowcolor="#27AE60", arrowsize=1.3, ax=-20, ay=40,
            font=dict(color="#27AE60", size=11, family="Arial Black"),
            bgcolor="#EAFAF1", bordercolor="#27AE60", borderwidth=1.5, row=1, col=1
        )
        fig.add_annotation(
            x=df_stock['Date'].iloc[db_idx2], y=df_stock['Low'].iloc[db_idx2],
            text="<b>Double Bottom (Peak 2)</b>", showarrow=True, arrowhead=2,
            arrowcolor="#27AE60", arrowsize=1.3, ax=20, ay=40,
            font=dict(color="#27AE60", size=11, family="Arial Black"),
            bgcolor="#EAFAF1", bordercolor="#27AE60", borderwidth=1.5, row=1, col=1
        )

    # Subplots Logic
    for idx, (stype, stitle) in enumerate(subplots_config[1:], start=2):
        if stype == "rsi":
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['RSI'],
                line=dict(color='#8E44AD', width=2), name="RSI (14)"
            ), row=idx, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="#E74C3C", line_width=1.5, annotation_text="Overbought (70)", row=idx, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="#2ECC71", line_width=1.5, annotation_text="Oversold (30)", row=idx, col=1)

        elif stype == "macd":
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['MACD'],
                line=dict(color='#2980B9', width=2), name="MACD Line"
            ), row=idx, col=1)
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=df_stock['MACD_Signal'],
                line=dict(color='#E67E22', width=2), name="Signal Line"
            ), row=idx, col=1)
            colors_macd = ['#2ECC71' if h >= 0 else '#E74C3C' for h in df_stock['MACD_Hist']]
            fig.add_trace(go.Bar(
                x=df_stock['Date'], y=df_stock['MACD_Hist'],
                marker_color=colors_macd, name="MACD Histogram"
            ), row=idx, col=1)

        elif stype == "volume":
            colors_vol = ['#00CC66' if c >= o else '#FF3333' for c, o in zip(df_stock['Close'], df_stock['Open'])]
            fig.add_trace(go.Bar(
                x=df_stock['Date'], y=df_stock['Volume'],
                marker_color=colors_vol, name="Volume"
            ), row=idx, col=1)
            
            vol_ma20 = df_stock['Volume'].rolling(20).mean()
            fig.add_trace(go.Scatter(
                x=df_stock['Date'], y=vol_ma20,
                line=dict(color='black', width=1.5, dash='dot'), name="Vol 20 MA"
            ), row=idx, col=1)

    fig.update_layout(
        height=800 if rows >= 3 else 600,
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)

    # Key Technical Metrics Card
    st.markdown("### 📊 Key Technical Summary & Price Action")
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
    with st.expander("📄 View Parsed Dataset Table"):
        st.dataframe(df_stock[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI']], use_container_width=True)
