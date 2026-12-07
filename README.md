# 📈 Technical Stock Analysis & Strict Pattern Studio

An interactive, modular **Streamlit** dashboard for technical stock analysis inspired by **Helene Meisler's** traditional technical analysis workflow. Built with Plotly, pandas, SciPy, and yfinance.

---

## 🌟 Key Features

* **Full Stock Name Resolution**: Automatically resolves ticker symbols to their full corporate or ETF names (e.g., `SPDR S&P 500 ETF Trust (SPY)`, `Apple Inc. (AAPL)`, `Invesco QQQ Trust (QQQ)`).
* **Beginner's Step-by-Step Guide (`📖 User Guide & Quick Start`)**:
  * First-thing-you-see landing view in the left sidebar menu.
  * Clear visual breakdown dividing the screen into **1. The Control Desk (Left Panel)** and **2. The Display Window (Right Screen)**.
  * Plain-English 4-step walkthrough explaining ticker lookups, chart controls, pattern markers, and subplots.
* **Live Ticker Lookup & List Uploads**:
  * Direct live market lookup via `yfinance` with flexible date ranges (3M, 6M, 1Y, 2Y, 5Y).
  * Upload custom stock symbol lists (`.csv`, `.txt`) or paste raw ticker lists directly.
  * Downloadable sample ticker template (`sample_stock_tickers.csv`).
* **Ultra-Clean Modular Controls**:
  * **Zero-Clutter Defaults**: All overlays start OFF so you begin with a clean, unencumbered price chart.
  * **Price View**: Toggle between **Candlesticks** and **Line Chart (Close Price)**.
  * **Moving Averages & Bands**: Independently toggle **20 SMA**, **50 SMA**, **200 SMA**, and **Bollinger Bands** (20 SMA, 2 StdDev).
  * **Support & Resistance**: Dynamic resistance peak and support floor boundary lines.
* **Strict Geometric Pattern Recognition**:
  * Automatic identification of **Head & Shoulders Top**, **Inverse H&S Bottom**, **Double Tops**, and **Double Bottoms**.
  * **Strict Ratio Rules**: Enforces mathematical ratio constraints (minimum 1.5% head prominence, 4% shoulder symmetry) using `scipy.signal.find_peaks` to eliminate false or "loose" pattern calls.
  * **Minimal Hand-Drawn Annotations**: Clean `LS`, `H`, `RS`, `DT`, and `DB` labels pinned cleanly at price peaks with subtle dash-dot necklines.
* **Toggleable Oscillator Subplots**:
  * **RSI (14)** with 70/30 overbought/oversold threshold lines.
  * **MACD (12, 26, 9)** histogram and signal lines.
  * **Volume** bars with a 20-period moving average.

---

## 📁 Repository Structure

```text
├── helene_meisler_streamlit_app.py  # Main Streamlit application script
├── requirements.txt                 # Python dependencies for Streamlit Cloud
├── README.md                        # Project documentation & setup guide
├── sample_stock_tickers.csv         # Sample stock symbol upload template
└── sample_stock_ohlcv_template.csv  # Sample stock OHLCV data template
```

---

## 🚀 Quick Start (Local Setup)

### 1. Clone the Repository
```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd hm_tech_charts
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Streamlit App
```bash
streamlit run helene_meisler_streamlit_app.py
```

---

## ☁️ Deploying to Streamlit Community Cloud

1. Push your repository to **GitHub** (ensure `helene_meisler_streamlit_app.py` and `requirements.txt` are located in your repository root).
2. Sign in to Streamlit Community Cloud with your GitHub account.
3. Click **New app**, select your repository (`hm_tech_charts`), and set the main file path to: `helene_meisler_streamlit_app.py`
4. Click **Deploy**!

---

## 📦 Dependencies (`requirements.txt`)

```text
streamlit>=1.28.0
pandas>=2.0.0
numpy>=1.24.0
plotly>=5.15.0
yfinance>=0.2.28
openpyxl>=3.1.0
scipy>=1.10.0
```

---

## ⚠️ Disclaimer
*This project is for educational and analytical purposes only. It is not financial or investment advice.*
