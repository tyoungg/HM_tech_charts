# 📈 Technical Stock Analysis & Strict Pattern Studio

An interactive, modular **Streamlit** dashboard for technical stock analysis inspired by **Helene Meisler's** traditional technical analysis workflow. Built with Plotly, pandas, SciPy, and yfinance.

---

## 🌟 Key Features

* **Full Stock Name Resolution**: Automatically resolves ticker symbols to official names (e.g., , , ).
* **Live Ticker Lookup & List Uploads**:
  * Direct live market lookup via  with flexible date ranges (3M, 6M, 1Y, 2Y, 5Y).
  * Upload custom stock symbol lists (, ) or paste raw ticker lists directly.
  * Downloadable sample ticker template ().
* **Ultra-Clean Modular Controls**:
  * **Zero-Clutter Defaults**: Price charts default clean so you start with an unencumbered view.
  * **Price View**: Toggle between **Candlesticks** and **Line Chart (Close Price)**.
  * **Moving Averages & Bands**: Independently toggle **20 SMA**, **50 SMA**, **200 SMA**, and **Bollinger Bands** (20 SMA, 2 StdDev).
  * **Support & Resistance**: Dynamic resistance peak and support floor boundary lines.
* **Strict Geometric Pattern Recognition**:
  * Automatic identification of **Head & Shoulders Top**, **Double Tops**, and **Double Bottoms**.
  * **Strict Ratio Rules**: Enforces mathematical ratio constraints (minimum 1.5% head prominence, 4% shoulder symmetry) using  to eliminate false or "loose" pattern calls.
  * **Minimal Hand-Drawn Annotations**: Clean , , , , and  labels pinned cleanly at price peaks with subtle dash-dot necklines.
* **Original HTML Substack Gallery View**:
  * Seamlessly renders  or  directly inside Streamlit!

---

## 📁 Repository Structure



---

## 🚀 Quick Start (Local Setup)

### 1. Clone the Repository


### 2. Install Dependencies


### 3. Run the Streamlit App


---

## ☁️ Deploying to Streamlit Community Cloud

1. Push your repository to **GitHub** (ensure , , and your HTML file are in your repository root).
2. Sign in to Streamlit Community Cloud with your GitHub account.
3. Click **New app**, select your repository (), and set the main file path to: 
4. Click **Deploy**!

---

## 📦 Dependencies ()



---

## ⚠️ Disclaimer
*This project is for educational and analytical purposes only. It is not financial or investment advice.*
