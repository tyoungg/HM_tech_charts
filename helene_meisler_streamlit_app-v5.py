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
*Interactive Stock Candlestick Charting with Toggleable Bollinger Bands, Volume Subplots, High-Visibility Technical Indicators, and Custom Data File Uploads.*
""")

# --- Sidebar: Data Source Selection ---
st.sidebar.header("⚙️ Data Input & Settings")

data_source = st.sidebar.radio(
    "Select Data Source",
    ["Ticker Lookup (yfinance)", "Upload CSV / Excel File", "Paste Raw Text Data", "Demo Sample Stock Data"]
)

# Template CSV generator for users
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

df_stock = None
ticker_name = "Custom Stock Data"

if data_source == "Ticker Lookup (yfinance)":
    col_t1, col_t2 = st.sidebar.columns(2)
    with col_t1:
        ticker_input = st.text_input("Ticker Symbol", value="SPY").upper()
    with col_t2:
        timeframe = st.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)
    
    days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500, "5 Years": 1250}
    num_days = days_map[timeframe]
    ticker_name = ticker_input
    
    try:
        import yfinance as yf
        raw_data = yf.download(ticker_input, period=f"{num_days*2}d", interval="1d")
        if not raw_data.empty:
            if isinstance(raw_data.columns, pd.MultiIndex):
                raw_data.columns = raw_data.columns.get_level_values(0)
            df_stock = raw_data.tail(num_days).reset_index()
            st.sidebar.success(f"Fetched live data for {ticker_input} ({len(df_stock)} rows)")
    except Exception as e:
        st.sidebar.warning(f"Could not fetch yfinance data ({e}). Using sample data.")
        df_stock = get_sample_ohlcv(num_days, ticker_input)

elif data_source == "Upload CSV / Excel File":
    uploaded_file = st.sidebar.file_uploader("Upload Stock Data File", type=["csv", "xlsx"])
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                df_stock = pd.read_csv(uploaded_file)
            else:
                df_stock = pd.read_excel(uploaded_file)
            ticker_name = uploaded_file.name.split('.')[0].upper()
            st.sidebar.success(f"Loaded {uploaded_file.name} ({len(df_stock)} rows)")
        except Exception as e:
            st.sidebar.error(f"Error loading file: {e}")
    else:
        st.sidebar.info("Upload a file with columns: Date, Open, High, Low, Close, Volume")
        df_stock = get_sample_ohlcv(250, "UPLOAD_DEMO")
        ticker_name = "Uploaded Sample Stock"

elif data_source == "Paste Raw Text Data":
    raw_text = st.sidebar.text_area(
        "Paste CSV / Tab-Separated Data",
        value="Date,Open,High,Low,Close,Volume\n"
              "2026-03-01,450.50,453.20,449.10,452.80,45000000\n"
              "2026-03-02,452.80,455.00,451.00,451.20,52000000\n"
              "2026-03-03,451.20,458.10,451.00,457.90,61000000\n",
        height=150
    )
    if raw_text:
        try:
            df_stock = pd.read_csv(StringIO(raw_text))
            ticker_name = "Pasted Data"
            st.sidebar.success("Parsed pasted text successfully!")
        except Exception as e:
            st.sidebar.error(f"Error parsing text: {e}")
            df_stock = get_sample_ohlcv(250, "PASTE_DEMO")

else:  # Demo Sample Stock Data
    df_stock = get_sample_ohlcv(250, "DEMO_SPY")
    ticker_name = "SPY (Sample Data)"
    st.sidebar.success("Loaded 250 days of sample stock data.")

# Download template CSV button in sidebar
sample_csv_data = get_sample_ohlcv(250, "TEMPLATE").to_csv(index=False).encode('utf-8')
st.sidebar.markdown("---")
st.sidebar.markdown("### 📥 Sample Stock Template")
st.sidebar.download_button(
    label="Download Sample Stock CSV Template",
    data=sample_csv_data,
    file_name="sample_stock_ohlcv_template.csv",
    mime="text/csv",
    help="Download this template CSV to see the required format for uploading your own stock data."
)

# --- Indicator Settings ---
st.sidebar.markdown("---")
st.sidebar.header("🎯 Chart & Technical Indicator Controls")

selected_mas = st.sidebar.multiselect(
    "Moving Averages",
    ["20 SMA (Short-term)", "50 SMA (Medium-term)", "200 SMA (Long-term)"],
    default=["20 SMA (Short-term)", "50 SMA (Medium-term)"]
)

show_bb = st.sidebar.checkbox("Show Bollinger Bands (20 SMA, 2 StdDev)", value=True)
show_volume = st.sidebar.checkbox("Show Volume Subplot", value=True)
show_rsi = st.sidebar.checkbox("Show RSI Subplot (14-period)", value=True)
show_macd = st.sidebar.checkbox("Show MACD Subplot (12, 26, 9)", value=False)
show_patterns = st.sidebar.checkbox("High-Visibility Pattern Annotations", value=True)
show_sr_levels = st.sidebar.checkbox("Show Support & Resistance Zones", value=True)

# --- Data Validation & Calculation ---
if df_stock is not None and not df_stock.empty:
    # Ensure standard column names
    col_mapping = {col: col.capitalize() for col in df_stock.columns}
    df_stock = df_stock.rename(columns=col_mapping)
    
    required_cols = ['Date', 'Open', 'High', 'Low', 'Close']
    missing_cols = [c for c in required_cols if c not in df_stock.columns]
    
    if missing_cols:
        st.error(f"Missing required columns in dataset: {', '.join(missing_cols)}. Please check your input format.")
    else:
        df_stock['Date'] = pd.to_datetime(df_stock['Date'])
        df_stock = df_stock.sort_values('Date').reset_index(drop=True)
        
        if 'Volume' not in df_stock.columns:
            df_stock['Volume'] = 0

        # Technical Indicator Calculations
        df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
        df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
        df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()
        
        # Bollinger Bands Calculation
        std20 = df_stock['Close'].rolling(20).std()
        df_stock['BB_Upper'] = df_stock['SMA20'] + (2 * std20)
        df_stock['BB_Lower'] = df_stock['SMA20'] - (2 * std20)
        
        # RSI Calculation
        delta = df_stock['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss.replace(0, 1e-9)
        df_stock['RSI'] = 100 - (100 / (1 + rs))
        
        # MACD Calculation
        ema12 = df_stock['Close'].ewm(span=12, adjust=False).mean()
        ema26 = df_stock['Close'].ewm(span=26, adjust=False).mean()
        df_stock['MACD'] = ema12 - ema26
        df_stock['MACD_Signal'] = df_stock['MACD'].ewm(span=9, adjust=False).mean()
        df_stock['MACD_Hist'] = df_stock['MACD'] - df_stock['MACD_Signal']

        # Determine dynamic subplots structure
        subplots_config = [("price", f"{ticker_name} - Price & Moving Averages")]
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

        # 1. Main Candlestick Chart (Bold High-Visibility Styling)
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

        # Bollinger Bands Overlay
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

        # High-Visibility Moving Averages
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

        # Support & Resistance Bands
        if show_sr_levels and len(df_stock) >= 30:
            recent_high = df_stock['High'].tail(60).max()
            recent_low = df_stock['Low'].tail(60).min()
            
            fig.add_hline(y=recent_high, line_dash="dash", line_color="#E74C3C", line_width=2,
                          annotation_text=f"Resistance Zone (${recent_high:.2f})", annotation_position="top right", row=1, col=1)
            fig.add_hline(y=recent_low, line_dash="dash", line_color="#2ECC71", line_width=2,
                          annotation_text=f"Support Zone (${recent_low:.2f})", annotation_position="bottom right", row=1, col=1)

        # High-Visibility Pattern Annotations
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

        # Populate additional subplots according to config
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

        # Stock Summary Metrics Table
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
        with st.expander("📄 View Parsed Stock Dataset Table & Sample CSV Download Link"):
            st.markdown("You can download the template CSV file (`sample_stock_ohlcv_template.csv`) directly from your Studio panel or click the button below:")
            st.download_button(
                label="📥 Download Template CSV (`sample_stock_ohlcv_template.csv`)",
                data=sample_csv_data,
                file_name="sample_stock_ohlcv_template.csv",
                mime="text/csv"
            )
            st.dataframe(df_stock[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI']], use_container_width=True)
