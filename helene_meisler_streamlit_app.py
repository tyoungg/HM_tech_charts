import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime

# --- Page Configuration ---
st.set_page_config(
    page_title="Helene Meisler Market Breadth & Technical Analysis",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Title & Header ---
st.title("📈 Helene Meisler Technical Analysis & Market Breadth Suite")
st.markdown("""
*Traditional hand-drawn market breadth indicators, dropping-number forecasts, candlestick pattern visualization, and custom data input.*
""")

# --- Sidebar: Data Management & Options ---
st.sidebar.header("⚙️ Data Input & Settings")

data_source = st.sidebar.radio(
    "Breadth Data Source",
    ["Demo / Generated Market Breadth Data", "Upload CSV / Excel", "Paste Raw Text Data"]
)

@st.cache_data
def generate_sample_breadth_data(days=300):
    """Generates synthetic daily breadth data closely mimicking NYSE market statistics."""
    dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
    np.random.seed(42)
    
    # Generate realistic Net A/D oscillations
    sine_wave = np.sin(np.linspace(0, 12 * np.pi, days)) * 800
    noise = np.random.normal(0, 400, days)
    net_ad = sine_wave + noise
    
    advancing = np.maximum(500, 1500 + net_ad / 2 + np.random.normal(0, 100, days)).astype(int)
    declining = np.maximum(500, 1500 - net_ad / 2 + np.random.normal(0, 100, days)).astype(int)
    
    up_vol = advancing * np.random.uniform(1.2, 2.5, days) * 1e6
    down_vol = declining * np.random.uniform(1.2, 2.5, days) * 1e6
    
    new_highs = np.maximum(5, 80 + sine_wave / 15 + np.random.normal(0, 20, days)).astype(int)
    new_lows = np.maximum(5, 40 - sine_wave / 20 + np.random.normal(0, 15, days)).astype(int)
    
    df = pd.DataFrame({
        'Date': dates,
        'Advancing': advancing,
        'Declining': declining,
        'Net_AD': advancing - declining,
        'Up_Volume': up_vol,
        'Down_Volume': down_vol,
        'New_Highs': new_highs,
        'New_Lows': new_lows
    })
    return df

df_breadth = None

if data_source == "Demo / Generated Market Breadth Data":
    df_breadth = generate_sample_breadth_data()
    st.sidebar.success("Loaded 300 days of sample NYSE market breadth data.")

elif data_source == "Upload CSV / Excel":
    uploaded_file = st.sidebar.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx"])
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                df_breadth = pd.read_csv(uploaded_file)
            else:
                df_breadth = pd.read_excel(uploaded_file)
            st.sidebar.success(f"Successfully loaded '{uploaded_file.name}'!")
        except Exception as e:
            st.sidebar.error(f"Error reading file: {e}")
    else:
        st.info("Please upload a CSV or Excel file with columns: `Date`, `Advancing`, `Declining`, `Up_Volume`, `Down_Volume`, `New_Highs`, `New_Lows`.")
        df_breadth = generate_sample_breadth_data()

elif data_source == "Paste Raw Text Data":
    st.sidebar.markdown("Paste CSV-formatted or tab-separated text below:")
    raw_text = st.sidebar.text_area(
        "Raw Data Input",
        value="Date,Advancing,Declining,Up_Volume,Down_Volume,New_Highs,New_Lows\n"
              "2026-03-01,1850,1150,2400000000,1200000000,120,25\n"
              "2026-03-02,1200,1750,1400000000,2100000000,85,45\n"
              "2026-03-03,2100,900,3100000000,950000000,140,18\n",
        height=150
    )
    if raw_text:
        try:
            from io import StringIO
            df_breadth = pd.read_csv(StringIO(raw_text))
            st.sidebar.success("Successfully parsed pasted text!")
        except Exception as e:
            st.sidebar.error(f"Parsing error: {e}")
            df_breadth = generate_sample_breadth_data()

# Clean and calculate Helene Meisler Indicators
if df_breadth is not None and not df_breadth.empty:
    df_breadth['Date'] = pd.to_datetime(df_breadth['Date'])
    df_breadth = df_breadth.sort_values('Date').reset_index(drop=True)
    
    if 'Net_AD' not in df_breadth.columns:
        df_breadth['Net_AD'] = df_breadth['Advancing'] - df_breadth['Declining']
        
    # 1. 10-Day Overbought/Oversold Oscillator (10-day sum of Net A/D)
    df_breadth['Oscillator_10D'] = df_breadth['Net_AD'].rolling(window=10).sum()
    
    # 2. 30-Day Intermediate Oscillator (30-day SMA of Net A/D)
    df_breadth['Oscillator_30D'] = df_breadth['Net_AD'].rolling(window=30).mean()
    
    # 3. Mamis 30-Day Volume Ratio: 30-Day Up Vol / 30-Day (Up Vol + Down Vol) * 100
    total_vol = df_breadth['Up_Volume'] + df_breadth['Down_Volume']
    up_vol_30 = df_breadth['Up_Volume'].rolling(30).sum()
    tot_vol_30 = total_vol.rolling(30).sum()
    df_breadth['Mamis_Volume_Ratio'] = (up_vol_30 / tot_vol_30) * 100
    
    # 4. McClellan Oscillator & Summation Index
    ema19 = df_breadth['Net_AD'].ewm(span=19, adjust=False).mean()
    ema39 = df_breadth['Net_AD'].ewm(span=39, adjust=False).mean()
    df_breadth['McClellan_Oscillator'] = ema19 - ema39
    df_breadth['McClellan_Summation'] = df_breadth['McClellan_Oscillator'].cumsum()
    
    # 5. 10-Day Moving Average of New Highs & Lows
    df_breadth['Highs_10MA'] = df_breadth['New_Highs'].rolling(10).mean()
    df_breadth['Lows_10MA'] = df_breadth['New_Lows'].rolling(10).mean()


# --- Navigation Tabs ---
tab1, tab2, tab3 = st.tabs([
    "📈 Stock Lookup & Candlesticks", 
    "📊 Helene Meisler Market Breadth Suite", 
    "🖼️ Substack Technical Gallery View"
])


# ==========================================
# TAB 1: STOCK LOOKUP & CANDLESTICKS
# ==========================================
with tab1:
    st.subheader("Interactive Stock Candlestick Chart with Pattern Overlay")
    
    col_sym, col_period, col_ma = st.columns([2, 2, 3])
    with col_sym:
        ticker = st.text_input("Stock Ticker Symbol", value="SPY").upper()
    with col_period:
        period_choice = st.selectbox("Timeframe", ["3 Months", "6 Months", "1 Year", "2 Years"], index=2)
    with col_ma:
        ma_options = st.multiselect("Moving Averages", ["20 SMA", "50 SMA", "200 SMA"], default=["20 SMA", "50 SMA"])
        
    days_map = {"3 Months": 65, "6 Months": 125, "1 Year": 250, "2 Years": 500}
    num_days = days_map[period_choice]
    
    # Try fetching yfinance data if available, else generate synthetic OHLCV
    @st.cache_data
    def get_stock_data(symbol, days):
        try:
            import yfinance as yf
            data = yf.download(symbol, period=f"{days*2}d", interval="1d")
            if not data.empty:
                if isinstance(data.columns, pd.MultiIndex):
                    data.columns = data.columns.get_level_values(0)
                data = data.tail(days).reset_index()
                return data
        except Exception:
            pass
        
        # Fallback synthetic OHLC data
        dates = pd.date_range(end=datetime.date.today(), periods=days, freq='B')
        np.random.seed(hash(symbol) % 1000)
        base_price = 450.0
        returns = np.random.normal(0.0005, 0.012, days)
        price_path = base_price * np.exp(np.cumsum(returns))
        
        high = price_path * (1 + np.abs(np.random.normal(0, 0.008, days)))
        low = price_path * (1 - np.abs(np.random.normal(0, 0.008, days)))
        open_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
        close_p = low + (high - low) * np.random.uniform(0.2, 0.8, days)
        volume = np.random.randint(20000000, 80000000, days)
        
        return pd.DataFrame({
            'Date': dates, 'Open': open_p, 'High': high, 
            'Low': low, 'Close': close_p, 'Volume': volume
        })

    df_stock = get_stock_data(ticker, num_days)
    
    if not df_stock.empty:
        # Plotly Candlestick Figure
        fig = make_subplots(
            rows=2, cols=1, shared_xaxes=True, 
            vertical_spacing=0.05, row_heights=[0.75, 0.25],
            subplot_titles=[f"{ticker} Daily Price Action & Indicators", "Volume"]
        )
        
        # Candlestick
        fig.add_trace(go.Candlestick(
            x=df_stock['Date'],
            open=df_stock['Open'],
            high=df_stock['High'],
            low=df_stock['Low'],
            close=df_stock['Close'],
            name="Candlesticks"
        ), row=1, col=1)
        
        # Moving Averages
        if "20 SMA" in ma_options:
            df_stock['SMA20'] = df_stock['Close'].rolling(20).mean()
            fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA20'], line=dict(color='orange', width=1.5), name="20 SMA"), row=1, col=1)
        if "50 SMA" in ma_options:
            df_stock['SMA50'] = df_stock['Close'].rolling(50).mean()
            fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA50'], line=dict(color='blue', width=1.5), name="50 SMA"), row=1, col=1)
        if "200 SMA" in ma_options:
            df_stock['SMA200'] = df_stock['Close'].rolling(200).mean()
            fig.add_trace(go.Scatter(x=df_stock['Date'], y=df_stock['SMA200'], line=dict(color='purple', width=2), name="200 SMA"), row=1, col=1)
            
        # Pattern Annotations (Sample Pattern Overlay)
        st_pattern = st.checkbox("Overlay Example Chart Pattern Annotations", value=True)
        if st_pattern and len(df_stock) > 40:
            idx_mid = len(df_stock) // 2
            fig.add_annotation(
                x=df_stock['Date'].iloc[idx_mid], y=df_stock['High'].iloc[idx_mid],
                text="Potential Head & Shoulders Top", showarrow=True, arrowhead=2,
                arrowcolor="red", ax=0, ay=-40, font=dict(color="red", size=12)
            )
            fig.add_annotation(
                x=df_stock['Date'].iloc[-15], y=df_stock['Low'].iloc[-15],
                text="Support Level Re-test", showarrow=True, arrowhead=2,
                arrowcolor="green", ax=0, ay=40, font=dict(color="green", size=12)
            )

        # Volume chart
        colors = ['green' if c >= o else 'red' for c, o in zip(df_stock['Close'], df_stock['Open'])]
        fig.add_trace(go.Bar(
            x=df_stock['Date'], y=df_stock['Volume'],
            marker_color=colors, name="Volume"
        ), row=2, col=1)

        fig.update_layout(
            height=600,
            xaxis_rangeslider_visible=False,
            template="plotly_white",
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)


# ==========================================
# TAB 2: HELENE MEISLER MARKET BREADTH SUITE
# ==========================================
with tab2:
    st.subheader("Helene Meisler Core Breadth & Momentum Indicators")
    
    # 1. 10-Day Overbought / Oversold Oscillator & Dropping Numbers Forecast
    col_osc, col_drop = st.columns([3, 1])
    
    with col_osc:
        st.markdown("#### 1. 10-Day Overbought / Oversold Oscillator")
        st.caption("Calculated as the 10-day rolling sum of Net Advancing Issues (Advancing minus Declining).")
        
        fig_10d = go.Figure()
        fig_10d.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['Oscillator_10D'],
            mode='lines', name='10-Day Oscillator',
            line=dict(color='black', width=2)
        ))
        # Zero and Overbought/Oversold Threshold Lines
        fig_10d.add_hline(y=0, line_dash="solid", line_color="gray", annotation_text="Neutral Zero Line")
        fig_10d.add_hline(y=3000, line_dash="dash", line_color="red", annotation_text="Overbought (+3000)")
        fig_10d.add_hline(y=-3000, line_dash="dash", line_color="green", annotation_text="Oversold (-3000)")
        
        fig_10d.update_layout(height=350, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_10d, use_container_width=True)
        
    with col_drop:
        st.markdown("#### 🔍 Dropping Numbers Tracker")
        st.markdown("""
        *Helene Meisler's unique technique: tracking the historical Net A/D readings being dropped off the 10-day window.*
        """)
        
        # Display latest 5 dropping numbers
        latest_idx = len(df_breadth) - 1
        if latest_idx >= 10:
            dropping_df = df_breadth.iloc[latest_idx-9 : latest_idx+1][['Date', 'Net_AD']].copy()
            dropping_df['Date'] = dropping_df['Date'].dt.strftime('%Y-%m-%d')
            dropping_df.columns = ['Dropping Date', 'Net A/D']
            st.dataframe(dropping_df, use_container_width=True, height=220)
            
            today_drop = dropping_df.iloc[0]['Net A/D']
            if today_drop > 500:
                st.warning(f"⚠️ **High number dropping today ({today_drop:+,d})**: Market needs strong breadth to stay overbought.")
            elif today_drop < -500:
                st.success(f"📈 **Negative number dropping today ({today_drop:+,d})**: Easier for oscillator to rally!")
            else:
                st.info(f"ℹ️ **Moderate number dropping today ({today_drop:+,d})**.")

    st.markdown("---")
    
    # 2. Mamis 30-Day Volume Ratio & 30-Day Intermediate Oscillator
    col_vol, col_mc = st.columns(2)
    
    with col_vol:
        st.markdown("#### 2. Mamis 30-Day Volume Ratio")
        st.caption("30-Day Cumulative Up Volume / (Up Volume + Down Volume) %. Overbought > 55%, Oversold < 47%.")
        
        fig_mamis = go.Figure()
        fig_mamis.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['Mamis_Volume_Ratio'],
            mode='lines', name='Mamis Volume Ratio', line=dict(color='purple', width=2)
        ))
        fig_mamis.add_hline(y=55, line_dash="dash", line_color="red", annotation_text="Overbought (55%)")
        fig_mamis.add_hline(y=47, line_dash="dash", line_color="green", annotation_text="Oversold (47%)")
        fig_mamis.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mamis, use_container_width=True)

    with col_mc:
        st.markdown("#### 3. McClellan Summation Index")
        st.caption("Cumulative sum of the McClellan Oscillator (19 EMA minus 39 EMA of Net A/D).")
        
        fig_mc = go.Figure()
        fig_mc.add_trace(go.Scatter(
            x=df_breadth['Date'], y=df_breadth['McClellan_Summation'],
            mode='lines', name='McClellan Summation', line=dict(color='navy', width=2)
        ))
        fig_mc.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_mc, use_container_width=True)
        
    st.markdown("---")
    
    # 3. New Highs vs. New Lows
    st.markdown("#### 4. 52-Week New Highs vs. New Lows (10-Day Moving Average)")
    fig_hilo = go.Figure()
    fig_hilo.add_trace(go.Scatter(
        x=df_breadth['Date'], y=df_breadth['Highs_10MA'],
        mode='lines', name='10-Day MA New Highs', line=dict(color='green', width=2)
    ))
    fig_hilo.add_trace(go.Scatter(
        x=df_breadth['Date'], y=df_breadth['Lows_10MA'],
        mode='lines', name='10-Day MA New Lows', line=dict(color='red', width=2)
    ))
    fig_hilo.update_layout(height=320, template="plotly_white", margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_hilo, use_container_width=True)


# ==========================================
# TAB 3: SUBSTACK TECHNICAL GALLERY VIEW
# ==========================================
with tab3:
    st.subheader("Substack Daily Technicals Multi-Asset Gallery View")
    st.caption("Inspired by Substack chart galleries (e.g. Daily/Weekly technical grids across major indices & sectors).")
    
    gallery_symbols = ["SPY", "QQQ", "IWM", "XLF"]
    
    col1, col2 = st.columns(2)
    cols = [col1, col2, col1, col2]
    
    for idx, sym in enumerate(gallery_symbols):
        with cols[idx]:
            st.markdown(f"##### {sym} Technical Overview")
            df_sym = get_stock_data(sym, 120)
            
            fig_g = go.Figure()
            fig_g.add_trace(go.Candlestick(
                x=df_sym['Date'], open=df_sym['Open'], high=df_sym['High'],
                low=df_sym['Low'], close=df_sym['Close'], name=sym
            ))
            df_sym['SMA20'] = df_sym['Close'].rolling(20).mean()
            fig_g.add_trace(go.Scatter(x=df_sym['Date'], y=df_sym['SMA20'], line=dict(color='orange', width=1), name="20 SMA"))
            
            fig_g.update_layout(
                height=300,
                xaxis_rangeslider_visible=False,
                template="plotly_white",
                margin=dict(l=10, r=10, t=30, b=10)
            )
            st.plotly_chart(fig_g, use_container_width=True)

st.markdown("---")
st.markdown("🔹 *Created for Helene Meisler Traditional Technical Analysis Workflow.*")
