# AI Stock Prediction & Profit/Loss Analytics System

A full-stack web application for live stock tracking, ML-based price prediction,
and portfolio management. Built with **Flask** + **HTML/CSS/JS** + **Chart.js**.

---

## ⚡ Quick Setup

### 1. Prerequisites
- Python 3.10 or higher
- pip

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate          # Linux / macOS
venv\Scripts\activate             # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 📁 Project Structure

```
stock_prediction_system/
│
├── app.py                  ← Flask backend + REST API routes
├── stock_model.py          ← Data fetching, indicators, ML predictions
├── requirements.txt
├── database.db             ← Auto-created SQLite database
│
├── static/
│   ├── css/style.css       ← Dark terminal UI stylesheet
│   └── js/main.js          ← Chart.js helpers, AJAX, search, toast
│
├── templates/
│   ├── index.html          ← Home: market overview, gainers/losers, quick chart
│   ├── stock.html          ← Stock detail: live price, OHLCV, P/L calculator
│   ├── prediction.html     ← AI prediction dashboard + RSI chart
│   └── portfolio.html      ← Portfolio CRUD, allocation pie, P/L bar chart
│
├── reports/
│   └── report_generator.py ← PDF (ReportLab) + Excel (openpyxl) export
```

---

## 🗺️ Pages & Features

| Page | URL | Features |
|------|-----|----------|
| Home | `/` | Market indices, top gainers/losers, live ticker strip, quick chart |
| Stock Details | `/stock/<SYMBOL>` | OHLCV metrics, line/candlestick/volume charts, P/L calculator |
| AI Prediction | `/predict/<SYMBOL>` | LR + RF ensemble predictions, signal (BUY/SELL/HOLD), RSI chart |
| Portfolio | `/portfolio` | Add/remove holdings, live P/L, allocation pie chart, P/L bar chart |

### REST API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/live-price?symbol=AAPL` | Current price + change |
| GET | `/api/stock-info?symbol=AAPL` | Full OHLCV + fundamentals |
| GET | `/api/history?symbol=AAPL&period=1mo&interval=1d` | Historical OHLCV |
| GET | `/api/market-overview` | Indices, gainers, losers, trending |
| GET | `/api/prediction?symbol=AAPL` | ML price forecast + signal |
| GET | `/api/portfolio` | Get all holdings with live P/L |
| POST | `/api/portfolio` | Add a holding |
| DELETE | `/api/portfolio/<id>` | Remove a holding |
| GET | `/api/export/pdf/<SYMBOL>` | Download PDF report |
| GET | `/api/export/excel/<SYMBOL>` | Download Excel report |
| GET | `/api/search?q=APP` | Symbol autocomplete |

---

## 🤖 Machine Learning Module

**Models used:** Linear Regression + Random Forest Regressor (ensemble)

**Features engineered:**
- Moving Averages: MA5, MA20, MA50
- RSI (14-period)
- MACD + Signal Line
- Volume MA, Price Range, Volatility, Daily Returns

**Signal Generation Logic:**
- RSI < 30 → BUY signals (oversold)
- RSI > 70 → SELL signals (overbought)
- MA5 > MA20 → bullish crossover
- MACD > Signal → bullish momentum

---

## 📊 Supported Stock Symbols

Works with any Yahoo Finance symbol:
- **US stocks:** `AAPL`, `MSFT`, `TSLA`, `NVDA`, `GOOGL`, etc.
- **Indian stocks:** `TCS.NS`, `INFY.NS`, `RELIANCE.NS`, `HDFCBANK.NS`, etc.
- **Indices:** `^GSPC` (S&P 500), `^NSEI` (Nifty 50), `^DJI` (Dow Jones)

---

## ⚠️ Disclaimer

This application is for **educational purposes only**.
Stock predictions are based on historical patterns and machine learning models.
**This is NOT financial advice.** Past performance does not guarantee future results.

---

## 🛠️ Customisation

- **Add more ML models:** Edit `stock_model.py` — add XGBoost or LSTM as new predictor classes
- **Style changes:** All CSS variables are in `:root` in `static/css/style.css`
- **More symbols:** Add entries to the `stocks` list in `/api/search` in `app.py`
- **Database:** SQLite auto-initialises on first run; schema is in `init_db()` in `app.py`
