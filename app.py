"""
AI Stock Prediction & Profit/Loss Analytics System
Main Flask Application
"""

from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
import sqlite3
import json
import os
from datetime import datetime, timedelta
import traceback

# Import our custom modules
from stock_model import StockDataFetcher, StockPredictor, SignalGenerator
from reports.report_generator import ReportGenerator

app = Flask(__name__)
CORS(app)
app.secret_key = "stock_prediction_secret_2024"

DB_PATH = "database.db"


# ─────────────────────────────────────────────
# DATABASE SETUP
# ─────────────────────────────────────────────

def init_db():
    """Initialize SQLite database with required tables."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_symbol TEXT NOT NULL,
            buy_price REAL NOT NULL,
            quantity REAL NOT NULL,
            purchase_date TEXT NOT NULL,
            company_name TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_symbol TEXT NOT NULL,
            predicted_price REAL,
            prediction_date TEXT,
            model_used TEXT,
            next_hour REAL,
            next_day REAL,
            next_week REAL,
            signal TEXT
        )
    """)

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────────

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/stock/<symbol>")
def stock_detail(symbol):
    return render_template("stock.html", symbol=symbol.upper())


@app.route("/predict/<symbol>")
def prediction_page(symbol):
    return render_template("prediction.html", symbol=symbol.upper())


@app.route("/portfolio")
def portfolio_page():
    return render_template("portfolio.html")


# ─────────────────────────────────────────────
# LIVE PRICE API
# ─────────────────────────────────────────────

@app.route("/api/live-price")
def live_price():
    symbol = request.args.get("symbol", "AAPL")
    try:
        fetcher = StockDataFetcher(symbol)
        data = fetcher.get_live_price()
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/stock-info")
def stock_info():
    symbol = request.args.get("symbol", "AAPL")
    try:
        fetcher = StockDataFetcher(symbol)
        info = fetcher.get_stock_info()
        return jsonify({"success": True, "data": info})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/history")
def stock_history():
    symbol = request.args.get("symbol", "AAPL")
    period = request.args.get("period", "1d")
    interval = request.args.get("interval", "5m")
    try:
        fetcher = StockDataFetcher(symbol)
        data = fetcher.get_historical_data(period=period, interval=interval)
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/market-overview")
def market_overview():
    try:
        fetcher = StockDataFetcher("AAPL")
        data = fetcher.get_market_overview()
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# PREDICTION API
# ─────────────────────────────────────────────

@app.route("/api/prediction")
@app.route("/predict-api/<symbol>")
def predict_stock(symbol=None):
    if symbol is None:
        symbol = request.args.get("symbol", "AAPL")
    symbol = symbol.upper()
    try:
        predictor = StockPredictor(symbol)
        predictions = predictor.predict()

        # Cache prediction in DB
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO predictions (stock_symbol, predicted_price, prediction_date,
                model_used, next_hour, next_day, next_week, signal)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            symbol,
            predictions.get("next_day"),
            datetime.now().isoformat(),
            "ensemble",
            predictions.get("next_hour"),
            predictions.get("next_day"),
            predictions.get("next_week"),
            predictions.get("signal")
        ))
        conn.commit()
        conn.close()

        return jsonify({"success": True, "data": predictions})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# PORTFOLIO API
# ─────────────────────────────────────────────

@app.route("/api/portfolio", methods=["GET"])
def get_portfolio():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM portfolio ORDER BY purchase_date DESC")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()

        # Enrich with live prices
        enriched = []
        for row in rows:
            try:
                fetcher = StockDataFetcher(row["stock_symbol"])
                live = fetcher.get_live_price()
                current_price = live.get("price", row["buy_price"])
                pl = (current_price - row["buy_price"]) * row["quantity"]
                pl_pct = ((current_price - row["buy_price"]) / row["buy_price"]) * 100
                row["current_price"] = current_price
                row["profit_loss"] = round(pl, 2)
                row["profit_loss_pct"] = round(pl_pct, 2)
                row["current_value"] = round(current_price * row["quantity"], 2)
                row["invested_value"] = round(row["buy_price"] * row["quantity"], 2)
            except:
                row["current_price"] = row["buy_price"]
                row["profit_loss"] = 0
                row["profit_loss_pct"] = 0
                row["current_value"] = row["buy_price"] * row["quantity"]
                row["invested_value"] = row["buy_price"] * row["quantity"]
            enriched.append(row)

        return jsonify({"success": True, "data": enriched})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/portfolio", methods=["POST"])
def add_to_portfolio():
    try:
        data = request.json
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO portfolio (stock_symbol, buy_price, quantity, purchase_date, company_name)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["symbol"].upper(),
            float(data["buy_price"]),
            float(data["quantity"]),
            data.get("purchase_date", datetime.now().strftime("%Y-%m-%d")),
            data.get("company_name", data["symbol"].upper())
        ))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Stock added to portfolio"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/portfolio/<int:item_id>", methods=["DELETE"])
def remove_from_portfolio(item_id):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("DELETE FROM portfolio WHERE id = ?", (item_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Stock removed"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# REPORT EXPORT
# ─────────────────────────────────────────────

@app.route("/api/export/pdf/<symbol>")
def export_pdf(symbol):
    try:
        gen = ReportGenerator(symbol)
        path = gen.generate_pdf()
        return send_file(path, as_attachment=True,
                         download_name=f"{symbol}_report.pdf",
                         mimetype="application/pdf")
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/export/excel/<symbol>")
def export_excel(symbol):
    try:
        gen = ReportGenerator(symbol)
        path = gen.generate_excel()
        return send_file(path, as_attachment=True,
                         download_name=f"{symbol}_report.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# SEARCH API
# ─────────────────────────────────────────────

@app.route("/api/search")
def search_stocks():
    query = request.args.get("q", "").upper()
    # Common stock symbols for autocomplete
    stocks = [
        {"symbol": "AAPL", "name": "Apple Inc."},
        {"symbol": "MSFT", "name": "Microsoft Corporation"},
        {"symbol": "GOOGL", "name": "Alphabet Inc."},
        {"symbol": "AMZN", "name": "Amazon.com Inc."},
        {"symbol": "TSLA", "name": "Tesla Inc."},
        {"symbol": "META", "name": "Meta Platforms Inc."},
        {"symbol": "NVDA", "name": "NVIDIA Corporation"},
        {"symbol": "NFLX", "name": "Netflix Inc."},
        {"symbol": "AMD", "name": "Advanced Micro Devices"},
        {"symbol": "INTC", "name": "Intel Corporation"},
        {"symbol": "TCS.NS", "name": "Tata Consultancy Services"},
        {"symbol": "INFY.NS", "name": "Infosys Limited"},
        {"symbol": "RELIANCE.NS", "name": "Reliance Industries"},
        {"symbol": "HDFCBANK.NS", "name": "HDFC Bank"},
        {"symbol": "WIPRO.NS", "name": "Wipro Limited"},
        {"symbol": "TATAMOTORS.NS", "name": "Tata Motors"},
        {"symbol": "BAJFINANCE.NS", "name": "Bajaj Finance"},
        {"symbol": "ITC.NS", "name": "ITC Limited"},
    ]
    if query:
        results = [s for s in stocks if query in s["symbol"] or query in s["name"].upper()]
    else:
        results = stocks[:8]
    return jsonify({"success": True, "data": results})


if __name__ == "__main__":
    init_db()
    os.makedirs("reports", exist_ok=True)
    app.run(debug=True, port=5000)
