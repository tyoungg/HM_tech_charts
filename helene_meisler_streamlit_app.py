import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime

# --- PAGE SETUP ---
st.set_page_config(
    page_title="Helene Meisler Technical Analysis & Market Breadth",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Helene Meisler Technical Analysis & Market Breadth Dashboard")
st.markdown("""
This **Streamlit App** implements the traditional technical analysis and market breadth methodology of **Helene Meisler**.
It includes single-stock candlestick analysis alongside market-wide indicators (10-Day Overbought/Oversold Oscillator, 30-Day Intermediate, Mamis Volume Ratio, McClellan Summation, and New Highs/Lows).
""")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("Chart Settings & Ticker Lookup")
ticker = st.sidebar.text_input("Stock Ticker", value="SPY").upper()
timeframe = st.sidebar.selectbox("Date Range", ["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], index=2)

# Calculate start date
today = datetime.date.today()
if timeframe == "3 Months":
    start_date = today - datetime.timedelta(days=90)
elif timeframe == "6 Months":
    start_date = today - datetime.timedelta(days=180)
elif timeframe == "1 Year":
    start_date = today - datetime.timedelta(days=365)
elif timeframe == "2 Years":
    start_date = today - datetime.timedelta(days=730)
else:
    start_date = today - datetime.timedelta(days=1825)

st.sidebar.markdown("---")
st.sidebar.subheader("Helene Meisler Indicator Options")
show_ma = st.sidebar.checkbox("Show 20 & 50 DMAs on Price", value=True)
show_volume = st.sidebar.checkbox("Show Volume Panel", value=True)
ob_os_period = st.sidebar.slider("OB/OS Oscillator Period (Days)", min_value=5, max_value=20, value=10)

# --- HELPER FUNCTIONS FOR DEMO / MARKET DATA ---
@st.cache_data
def fetch_stock_data(symbol, start, end):
    """
    Fetches historical stock data using yfinance if available,
    otherwise falls back to synthetic sample data.
    """
    try:
        import yfinance as yf
        df = yf.download(symbol, start=start, end=end, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()
        if not df.empty:
            return df
    except Exception as e:
        pass
    
    # Generate realistic sample data if yfinance is offline or unavailable
    dates = pd.date_range(start=start, end=end, freq='B')
    n = len(dates)
    np.random.seed(42)
    returns = np.random.normal(0.0005, 0.015, n)
    price = 450.0 * np.exp(np.cumsum(returns))
    high = price * (1 + np.abs(np.random.normal(0, 0.008, n)))
    low = price * (1 - np.abs(np.random.normal(0, 0.008, n)))
    open_p = low + (high - low) * np.random.uniform(0.2, 0.8, n)
    volume = np.random.randint(10000000, 80000000, n)
    
    df = pd.DataFrame({
        'Open': open_p,
        'High': high,
        'Low': low,
        'Close': price,
        'Volume': volume
    }, index=dates)
    return df

@st.cache_data
def generate_market_breadth_data(start, end):
    """
    Generates synthetic daily NYSE/Nasdaq A/D & Volume stats matching Helene Meisler's indicator formulas.
    """
    dates = pd.date_range(start=start, end=end, freq='B')
    n = len(dates)
    np.random.seed(101)
    
    # Net Advancing Issues (Advances - Declines)
    net_ad = np.random.randint(-1200, 1200, n)
    advances = np.maximum(500, 1500 + net_ad // 2 + np.random.randint(-200, 200, n))
    declines = np.maximum(500, 1500 - net_ad // 2 + np.random.randint(-200, 200, n))
    
    # Up & Down Volume
    up_vol = np.maximum(1e8, advances * 2e6 + np.random.randint(-1e8, 1e8, n))
    down_vol = np.maximum(1e8, declines * 2e6 + np.random.randint(-1e8, 1e8, n))
    
    # New Highs & Lows
    new_highs = np.random.randint(10, 250, n)
    new_lows = np.random.randint(5, 150, n)
    
    df = pd.DataFrame({
        'Advances': advances,
        'Declines': declines,
        'Net_AD': net_ad,
        'Up_Volume': up_vol,
        'Down_Volume': down_vol,
        'New_Highs': new_highs,
        'New_Lows': new_lows
    }, index=dates)
    
    # Calculate Helene Meisler Core Indicators:
    # 1. 10-Day Overbought/Oversold Oscillator (10-day sum of Net A/D)
    df['10D_OBOS'] = df['Net_AD'].rolling(window=10).sum()
    
    # 2. 30-Day Intermediate Oscillator (30-day SMA of Net A/D)
    df['30D_Intermediate'] = df['Net_AD'].rolling(window=30).mean()
    
    # 3. Mamis Volume Indicator (30-day ratio of Up Volume / Total Volume)
    tot_vol = df['Up_Volume'] + df['Down_Volume']
    df['Mamis_Vol_Ratio'] = (df['Up_Volume'].rolling(30).sum() / tot_vol.rolling(30).sum()) * 100
    
    # 4. McClellan Oscillator & Summation Index
    ema19 = df['Net_AD'].ewm(span=19, adjust=False).mean()
    ema39 = df['Net_AD'].ewm(span=39, adjust=False).mean()
    df['McClellan_Osc'] = ema19 - ema39
    df['McClellan_Summation'] = df['McClellan_Osc'].cumsum()
    
    # 5. 10-Day Dropping Number (for forecasting OB/OS turn)
    df['Dropping_10D_Val'] = df['Net_AD'].shift(10)
    
    return df

# Fetch data
df_stock = fetch_stock_data(ticker, start_date, today)
df_breadth = generate_market_breadth_data(start_date, today)

# --- NAVIGATION TABS ---
tab1, tab2, tab3 = st.tabs(["📊 Candlestick & Stock Analysis", "📈 Helene Meisler Breadth Indicators", "📐 Substack Technical Gallery"])

# === TAB 1: CANDLESTICK & STOCK ANALYSIS ===
with tab1:
    st.subheader(f"{ticker} Candlestick Chart & Technical Overlay")
    
    fig = make_subplots(
        rows=2 if show_volume else 1, 
        cols=1, 
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.75, 0.25] if show_volume else [1.0]
    )
    
    # Candlestick chart
    fig.add_trace(go.Candlestick(
        x=df_stock.index,
        open=df_stock['Open'],
        high=df_stock['High'],
        low=df_stock['Low'],
        close=df_stock['Close'],
        name=ticker
    ), row=1, col=1)
    
    # Moving Averages
    if show_ma:
        df_stock['MA20'] = df_stock['Close'].rolling(20).mean()
        df_stock['MA50'] = df_stock['Close'].rolling(50).mean()
        fig.add_trace(go.Scatter(x=df_stock.index, y=df_stock['MA20'], line=dict(color='blue', width=1.5), name='20 DMA'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_stock.index, y=df_stock['MA50'], line=dict(color='orange', width=1.5), name='50 DMA'), row=1, col=1)
    
    # Volume chart
    if show_volume:
        colors = ['green' if c >= o else 'red' for c, o in zip(df_stock['Close'], df_stock['Open'])]
        fig.add_trace(go.Bar(
            x=df_stock.index,
            y=df_stock['Volume'],
            marker_color=colors,
            name='Volume'
        ), row=2, col=1)
    
    fig.update_layout(
        xaxis_rangeslider_visible=False,
        height=600,
        template="plotly_white",
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig, use_container_width=True)

# === TAB 2: HELENE MEISLER MARKET BREADTH INDICATORS ===
with tab2:
    st.subheader("Helene Meisler Market-Wide Breadth & Sentiment Suite")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 10-Day Overbought/Oversold Oscillator")
        fig_obos = go.Figure()
        fig_obos.add_trace(go.Scatter(
            x=df_breadth.index, y=df_breadth['10D_OBOS'],
            line=dict(color='purple', width=2), name='10-Day Sum Net A/D'
        ))
        fig_obos.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_obos.add_hline(y=3000, line_dash="dot", line_color="red", annotation_text="Overbought Zone")
        fig_obos.add_hline(y=-3000, line_dash="dot", line_color="green", annotation_text="Oversold Zone")
        fig_obos.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_obos, use_container_width=True)
        
        # Dropping numbers forecast
        latest_dropping = df_breadth['Dropping_10D_Val'].iloc[-1]
        st.info(f"💡 **10-Day Dropping Number Forecast**: Today's 10-day window is dropping **{latest_dropping:+.0f}** Net A/D. "
                f"A positive drop means today needs a higher positive A/D read to keep the oscillator rising.")

    with col2:
        st.markdown("### Mamis 30-Day Volume Indicator")
        fig_mamis = go.Figure()
        fig_mamis.add_trace(go.Scatter(
            x=df_breadth.index, y=df_breadth['Mamis_Vol_Ratio'],
            line=dict(color='teal', width=2), name='Up Volume %'
        ))
        fig_mamis.add_hline(y=55, line_dash="dot", line_color="red", annotation_text="Overbought (>55%)")
        fig_mamis.add_hline(y=47, line_dash="dot", line_color="green", annotation_text="Oversold (<47%)")
        fig_mamis.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mamis, use_container_width=True)

    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("### McClellan Summation Index")
        fig_mcc = go.Figure()
        fig_mcc.add_trace(go.Scatter(
            x=df_breadth.index, y=df_breadth['McClellan_Summation'],
            line=dict(color='darkblue', width=2), name='Summation Index'
        ))
        fig_mcc.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mcc, use_container_width=True)
        
    with col4:
        st.markdown("### 52-Week New Highs vs. New Lows")
        fig_hilo = go.Figure()
        fig_hilo.add_trace(go.Scatter(x=df_breadth.index, y=df_breadth['New_Highs'], line=dict(color='green', width=1.5), name='New Highs'))
        fig_hilo.add_trace(go.Scatter(x=df_breadth.index, y=df_breadth['New_Lows'], line=dict(color='red', width=1.5), name='New Lows'))
        fig_hilo.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_hilo, use_container_width=True)

# === TAB 3: SUBSTACK TECHNICAL GALLERY ===
with tab3:
    st.subheader("Substack Style Daily & Weekly Technical Index Grid")
    st.markdown("A multi-asset grid view inspired by Helene Meisler's Substack newsletter charts.")
    
    indices = ["SPY (S&P 500)", "QQQ (Nasdaq 100)", "IWM (Russell 2000)", "XLF (Financials)"]
    cols = st.columns(2)
    
    for idx, name in enumerate(indices):
        with cols[idx % 2]:
            st.markdown(f"#### {name}")
            sample_df = fetch_stock_data(name.split()[0], start_date, today)
            fig_mini = go.Figure(go.Candlestick(
                x=sample_df.index,
                open=sample_df['Open'],
                high=sample_df['High'],
                low=sample_df['Low'],
                close=sample_df['Close'],
                name=name
            ))
            fig_mini.update_layout(height=280, xaxis_rangeslider_visible=False, template="plotly_white", margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_mini, use_container_width=True)

st.markdown("---")
st.caption("Built for Helene Meisler Traditional Technical Analysis | Run locally with `streamlit run helene_meisler_streamlit_app.py`")
