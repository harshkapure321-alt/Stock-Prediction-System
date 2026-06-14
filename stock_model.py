"""
stock_model.py
Handles data fetching, technical indicators, and ML predictions.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler


# ─────────────────────────────────────────────
# DATA FETCHER
# ─────────────────────────────────────────────

class StockDataFetcher:
    def __init__(self, symbol: str):
        self.symbol = symbol.upper()
        self.ticker = yf.Ticker(self.symbol)

    def get_live_price(self) -> dict:
        info = self.ticker.fast_info
        hist = self.ticker.history(period="2d", interval="1d")
        try:
            price = float(info.last_price)
        except:
            price = float(hist["Close"].iloc[-1]) if not hist.empty else 0.0

        prev_close = float(hist["Close"].iloc[-2]) if len(hist) >= 2 else price
        change = price - prev_close
        change_pct = (change / prev_close * 100) if prev_close else 0

        return {
            "symbol": self.symbol,
            "price": round(price, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "timestamp": datetime.now().isoformat()
        }

    def get_stock_info(self) -> dict:
        try:
            info = self.ticker.info
            hist = self.ticker.history(period="1d", interval="1m")
            fast = self.ticker.fast_info

            price = round(float(fast.last_price), 2)
            open_p = round(float(fast.open), 2) if hasattr(fast, "open") else price
            high = round(float(fast.day_high), 2) if hasattr(fast, "day_high") else price
            low = round(float(fast.day_low), 2) if hasattr(fast, "day_low") else price
            volume = int(fast.last_volume) if hasattr(fast, "last_volume") else 0
            mkt_cap = info.get("marketCap", 0)

            return {
                "symbol": self.symbol,
                "name": info.get("longName", self.symbol),
                "price": price,
                "open": open_p,
                "high": high,
                "low": low,
                "volume": volume,
                "market_cap": mkt_cap,
                "sector": info.get("sector", "N/A"),
                "industry": info.get("industry", "N/A"),
                "pe_ratio": info.get("trailingPE", "N/A"),
                "52w_high": info.get("fiftyTwoWeekHigh", "N/A"),
                "52w_low": info.get("fiftyTwoWeekLow", "N/A"),
                "currency": info.get("currency", "USD"),
            }
        except Exception as e:
            return {"symbol": self.symbol, "name": self.symbol, "error": str(e)}

    def get_historical_data(self, period="1mo", interval="1d") -> list:
        hist = self.ticker.history(period=period, interval=interval)
        if hist.empty:
            return []

        result = []
        for idx, row in hist.iterrows():
            result.append({
                "time": idx.isoformat(),
                "open": round(float(row["Open"]), 4),
                "high": round(float(row["High"]), 4),
                "low": round(float(row["Low"]), 4),
                "close": round(float(row["Close"]), 4),
                "volume": int(row["Volume"])
            })
        return result

    def get_market_overview(self) -> dict:
        """Return summary data for popular indices and trending stocks."""
        indices = {
            "S&P 500": "^GSPC",
            "NASDAQ": "^IXIC",
            "Dow Jones": "^DJI",
            "Nifty 50": "^NSEI",
        }
        index_data = []
        for name, sym in indices.items():
            try:
                t = yf.Ticker(sym)
                fi = t.fast_info
                h = t.history(period="2d", interval="1d")
                price = round(float(fi.last_price), 2)
                prev = float(h["Close"].iloc[-2]) if len(h) >= 2 else price
                chg = round(((price - prev) / prev) * 100, 2)
                index_data.append({"name": name, "symbol": sym, "price": price, "change_pct": chg})
            except:
                pass

        # Trending popular tickers
        trending_syms = ["AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "META", "GOOGL", "AMD"]
        gainers, losers, trending = [], [], []

        for sym in trending_syms:
            try:
                t = yf.Ticker(sym)
                fi = t.fast_info
                h = t.history(period="2d", interval="1d")
                price = round(float(fi.last_price), 2)
                prev = float(h["Close"].iloc[-2]) if len(h) >= 2 else price
                chg = round(((price - prev) / prev) * 100, 2)
                entry = {"symbol": sym, "price": price, "change_pct": chg}
                trending.append(entry)
                if chg >= 0:
                    gainers.append(entry)
                else:
                    losers.append(entry)
            except:
                pass

        gainers = sorted(gainers, key=lambda x: x["change_pct"], reverse=True)[:5]
        losers = sorted(losers, key=lambda x: x["change_pct"])[:5]

        return {"indices": index_data, "gainers": gainers, "losers": losers, "trending": trending}


# ─────────────────────────────────────────────
# TECHNICAL INDICATORS
# ─────────────────────────────────────────────

def compute_rsi(series: pd.Series, period=14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def compute_macd(series: pd.Series):
    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd, signal


def compute_bollinger(series: pd.Series, window=20):
    sma = series.rolling(window=window).mean()
    std = series.rolling(window=window).std()
    upper = sma + 2 * std
    lower = sma - 2 * std
    return upper, sma, lower


# ─────────────────────────────────────────────
# PREDICTOR
# ─────────────────────────────────────────────

class StockPredictor:
    def __init__(self, symbol: str):
        self.symbol = symbol.upper()
        self.ticker = yf.Ticker(self.symbol)

    def _prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["MA5"] = df["Close"].rolling(5).mean()
        df["MA20"] = df["Close"].rolling(20).mean()
        df["MA50"] = df["Close"].rolling(50).mean()
        df["RSI"] = compute_rsi(df["Close"])
        df["MACD"], df["MACD_Signal"] = compute_macd(df["Close"])
        df["Vol_MA"] = df["Volume"].rolling(10).mean()
        df["Volatility"] = df["Close"].pct_change().rolling(10).std()
        df["Returns"] = df["Close"].pct_change()
        df["Price_Range"] = df["High"] - df["Low"]
        df.dropna(inplace=True)
        return df

    def predict(self) -> dict:
        # Fetch 6 months of daily data
        hist = self.ticker.history(period="6mo", interval="1d")
        if len(hist) < 30:
            raise ValueError("Not enough historical data to predict.")

        df = self._prepare_features(hist)

        feature_cols = ["MA5", "MA20", "MA50", "RSI", "MACD", "Vol_MA",
                        "Volatility", "Returns", "Price_Range", "Volume", "Open", "High", "Low"]
        X = df[feature_cols].values
        y = df["Close"].values

        scaler_X = MinMaxScaler()
        scaler_y = MinMaxScaler()
        X_scaled = scaler_X.fit_transform(X)
        y_scaled = scaler_y.fit_transform(y.reshape(-1, 1)).ravel()

        # Linear Regression
        lr = LinearRegression()
        lr.fit(X_scaled, y_scaled)

        # Random Forest
        rf = RandomForestRegressor(n_estimators=100, random_state=42)
        rf.fit(X_scaled, y_scaled)

        # Use last row to predict "next"
        last_X = X_scaled[-1].reshape(1, -1)
        lr_pred = scaler_y.inverse_transform(lr.predict(last_X).reshape(-1, 1))[0][0]
        rf_pred = scaler_y.inverse_transform(rf.predict(last_X).reshape(-1, 1))[0][0]

        current_price = float(df["Close"].iloc[-1])

        # Ensemble prediction
        ensemble_pred = (lr_pred * 0.3 + rf_pred * 0.7)

        # Simulate hour / week predictions with noise
        volatility = float(df["Volatility"].iloc[-1]) if df["Volatility"].iloc[-1] else 0.01
        next_hour = round(current_price * (1 + np.random.uniform(-volatility, volatility) * 0.5), 4)
        next_day = round(ensemble_pred, 4)
        next_week = round(current_price * (ensemble_pred / current_price) ** 5, 4)

        signal_gen = SignalGenerator(df)
        signal = signal_gen.generate_signal()

        rsi_val = float(df["RSI"].iloc[-1])
        ma5 = float(df["MA5"].iloc[-1])
        ma20 = float(df["MA20"].iloc[-1])

        return {
            "symbol": self.symbol,
            "current_price": round(current_price, 4),
            "next_hour": next_hour,
            "next_day": next_day,
            "next_week": next_week,
            "signal": signal,
            "rsi": round(rsi_val, 2),
            "ma5": round(ma5, 4),
            "ma20": round(ma20, 4),
            "lr_pred": round(lr_pred, 4),
            "rf_pred": round(rf_pred, 4),
            "change_pct": round(((next_day - current_price) / current_price) * 100, 2),
        }


# ─────────────────────────────────────────────
# SIGNAL GENERATOR
# ─────────────────────────────────────────────

class SignalGenerator:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def generate_signal(self) -> str:
        rsi = float(self.df["RSI"].iloc[-1])
        ma5 = float(self.df["MA5"].iloc[-1])
        ma20 = float(self.df["MA20"].iloc[-1])
        macd = float(self.df["MACD"].iloc[-1])
        macd_sig = float(self.df["MACD_Signal"].iloc[-1])

        buy_signals = 0
        sell_signals = 0

        # RSI
        if rsi < 30:
            buy_signals += 2
        elif rsi > 70:
            sell_signals += 2

        # Moving Average crossover
        if ma5 > ma20:
            buy_signals += 1
        else:
            sell_signals += 1

        # MACD crossover
        if macd > macd_sig:
            buy_signals += 1
        else:
            sell_signals += 1

        if buy_signals > sell_signals:
            return "BUY"
        elif sell_signals > buy_signals:
            return "SELL"
        else:
            return "HOLD"
