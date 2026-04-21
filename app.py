"""
MarketPulse Backend — Flask API
Secure user management, stock data proxy, portfolio storage
Run: pip install flask flask-cors flask-jwt-extended requests python-dotenv && python app.py
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, requests, os, json
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET", "marketpulse-secret-change-in-prod")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:5500"])

jwt = JWTManager(app)

ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "demo")
DB_PATH = "marketpulse.db"

# ─── DATABASE SETUP ────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT UNIQUE NOT NULL,
            email       TEXT UNIQUE NOT NULL,
            password    TEXT NOT NULL,
            role        TEXT DEFAULT 'user',
            language    TEXT DEFAULT 'en',
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS portfolios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            symbol      TEXT NOT NULL,
            shares      REAL NOT NULL,
            buy_price   REAL NOT NULL,
            bought_at   TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS watchlists (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            symbol      TEXT NOT NULL,
            UNIQUE(user_id, symbol)
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            symbol      TEXT NOT NULL,
            target_price REAL NOT NULL,
            direction   TEXT NOT NULL,
            triggered   INTEGER DEFAULT 0,
            created_at  TEXT DEFAULT (datetime('now'))
        );
    """)
    # Seed demo user
    try:
        db.execute(
            "INSERT INTO users (username, email, password, role) VALUES (?,?,?,?)",
            ("demo", "demo@marketpulse.com",
             generate_password_hash("demo123"), "admin")
        )
        db.commit()
    except:
        pass
    db.close()

init_db()

# ─── AUTH ROUTES ───────────────────────────────────────────────────────────────

@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.json
    if not all(k in data for k in ["username", "email", "password"]):
        return jsonify({"error": "username, email and password required"}), 400
    try:
        db = get_db()
        db.execute(
            "INSERT INTO users (username, email, password) VALUES (?,?,?)",
            (data["username"], data["email"],
             generate_password_hash(data["password"]))
        )
        db.commit()
        db.close()
        return jsonify({"message": "Account created successfully"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username or email already exists"}), 409

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.json
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username=? OR email=?",
        (data.get("username",""), data.get("username",""))
    ).fetchone()
    db.close()
    if not user or not check_password_hash(user["password"], data.get("password","")):
        return jsonify({"error": "Invalid credentials"}), 401
    token = create_access_token(identity=str(user["id"]))
    return jsonify({
        "token": token,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "language": user["language"]
        }
    })

@app.route("/api/auth/me", methods=["GET"])
@jwt_required()
def me():
    uid = get_jwt_identity()
    db = get_db()
    user = db.execute("SELECT id,username,email,role,language,created_at FROM users WHERE id=?", (uid,)).fetchone()
    db.close()
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(dict(user))

@app.route("/api/auth/language", methods=["PUT"])
@jwt_required()
def set_language():
    uid = get_jwt_identity()
    lang = request.json.get("language", "en")
    db = get_db()
    db.execute("UPDATE users SET language=? WHERE id=?", (lang, uid))
    db.commit()
    db.close()
    return jsonify({"message": "Language updated", "language": lang})

# ─── STOCK DATA ROUTES ─────────────────────────────────────────────────────────

@app.route("/api/stocks/quote/<symbol>", methods=["GET"])
@jwt_required()
def get_quote(symbol):
    symbol = symbol.upper()
    try:
        r = requests.get(
            "https://www.alphavantage.co/query",
            params={"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": ALPHA_VANTAGE_KEY},
            timeout=8
        )
        data = r.json()
        q = data.get("Global Quote", {})
        if not q or not q.get("05. price"):
            return jsonify({"error": f"Symbol '{symbol}' not found"}), 404
        return jsonify({
            "symbol": symbol,
            "price": float(q["05. price"]),
            "change": float(q["09. change"]),
            "change_pct": q["10. change percent"].replace("%",""),
            "volume": int(q["06. volume"]),
            "high": float(q["03. high"]),
            "low": float(q["04. low"]),
            "open": float(q["02. open"]),
            "prev_close": float(q["08. previous close"]),
            "updated_at": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stocks/history/<symbol>", methods=["GET"])
@jwt_required()
def get_history(symbol):
    symbol = symbol.upper()
    interval = request.args.get("interval", "daily")
    fn = "TIME_SERIES_INTRADAY&interval=5min" if interval == "intraday" else "TIME_SERIES_DAILY"
    try:
        r = requests.get(
            "https://www.alphavantage.co/query",
            params={"function": fn, "symbol": symbol, "apikey": ALPHA_VANTAGE_KEY},
            timeout=10
        )
        data = r.json()
        key = "Time Series (5min)" if interval == "intraday" else "Time Series (Daily)"
        ts = data.get(key, {})
        if not ts:
            return jsonify({"error": "No history data"}), 404
        entries = sorted(ts.items())[-90:]
        return jsonify({
            "symbol": symbol,
            "interval": interval,
            "data": [{"date": k, "close": float(v["4. close"]), "volume": int(v["5. volume"])} for k,v in entries]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stocks/search", methods=["GET"])
@jwt_required()
def search_stocks():
    q = request.args.get("q", "")
    try:
        r = requests.get(
            "https://www.alphavantage.co/query",
            params={"function": "SYMBOL_SEARCH", "keywords": q, "apikey": ALPHA_VANTAGE_KEY},
            timeout=8
        )
        matches = r.json().get("bestMatches", [])
        return jsonify([{
            "symbol": m["1. symbol"],
            "name": m["2. name"],
            "type": m["3. type"],
            "region": m["4. region"],
            "currency": m["8. currency"]
        } for m in matches[:8]])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─── WATCHLIST ROUTES ──────────────────────────────────────────────────────────

@app.route("/api/watchlist", methods=["GET"])
@jwt_required()
def get_watchlist():
    uid = get_jwt_identity()
    db = get_db()
    rows = db.execute("SELECT symbol FROM watchlists WHERE user_id=?", (uid,)).fetchall()
    db.close()
    return jsonify([r["symbol"] for r in rows])

@app.route("/api/watchlist", methods=["POST"])
@jwt_required()
def add_to_watchlist():
    uid = get_jwt_identity()
    sym = request.json.get("symbol","").upper()
    if not sym:
        return jsonify({"error": "symbol required"}), 400
    db = get_db()
    try:
        db.execute("INSERT INTO watchlists (user_id, symbol) VALUES (?,?)", (uid, sym))
        db.commit()
    except sqlite3.IntegrityError:
        pass
    db.close()
    return jsonify({"message": f"{sym} added to watchlist"})

@app.route("/api/watchlist/<symbol>", methods=["DELETE"])
@jwt_required()
def remove_watchlist(symbol):
    uid = get_jwt_identity()
    db = get_db()
    db.execute("DELETE FROM watchlists WHERE user_id=? AND symbol=?", (uid, symbol.upper()))
    db.commit()
    db.close()
    return jsonify({"message": f"{symbol} removed"})

# ─── PORTFOLIO ROUTES ──────────────────────────────────────────────────────────

@app.route("/api/portfolio", methods=["GET"])
@jwt_required()
def get_portfolio():
    uid = get_jwt_identity()
    db = get_db()
    rows = db.execute("SELECT * FROM portfolios WHERE user_id=?", (uid,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/portfolio", methods=["POST"])
@jwt_required()
def add_holding():
    uid = get_jwt_identity()
    d = request.json
    if not all(k in d for k in ["symbol","shares","buy_price"]):
        return jsonify({"error": "symbol, shares, buy_price required"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO portfolios (user_id, symbol, shares, buy_price) VALUES (?,?,?,?)",
        (uid, d["symbol"].upper(), float(d["shares"]), float(d["buy_price"]))
    )
    db.commit()
    db.close()
    return jsonify({"message": "Holding added"}), 201

@app.route("/api/portfolio/<int:holding_id>", methods=["DELETE"])
@jwt_required()
def remove_holding(holding_id):
    uid = get_jwt_identity()
    db = get_db()
    db.execute("DELETE FROM portfolios WHERE id=? AND user_id=?", (holding_id, uid))
    db.commit()
    db.close()
    return jsonify({"message": "Holding removed"})

# ─── ALERTS ROUTES ─────────────────────────────────────────────────────────────

@app.route("/api/alerts", methods=["GET"])
@jwt_required()
def get_alerts():
    uid = get_jwt_identity()
    db = get_db()
    rows = db.execute("SELECT * FROM alerts WHERE user_id=?", (uid,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/alerts", methods=["POST"])
@jwt_required()
def create_alert():
    uid = get_jwt_identity()
    d = request.json
    if not all(k in d for k in ["symbol","target_price","direction"]):
        return jsonify({"error": "symbol, target_price, direction required"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO alerts (user_id, symbol, target_price, direction) VALUES (?,?,?,?)",
        (uid, d["symbol"].upper(), float(d["target_price"]), d["direction"])
    )
    db.commit()
    db.close()
    return jsonify({"message": "Alert created"}), 201

@app.route("/api/alerts/<int:alert_id>", methods=["DELETE"])
@jwt_required()
def delete_alert(alert_id):
    uid = get_jwt_identity()
    db = get_db()
    db.execute("DELETE FROM alerts WHERE id=? AND user_id=?", (alert_id, uid))
    db.commit()
    db.close()
    return jsonify({"message": "Alert deleted"})

# ─── ADMIN ROUTES ──────────────────────────────────────────────────────────────

@app.route("/api/admin/users", methods=["GET"])
@jwt_required()
def list_users():
    uid = get_jwt_identity()
    db = get_db()
    me = db.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
    if not me or me["role"] != "admin":
        db.close()
        return jsonify({"error": "Admin access required"}), 403
    users = db.execute("SELECT id,username,email,role,created_at FROM users").fetchall()
    db.close()
    return jsonify([dict(u) for u in users])

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "version": "1.0.0", "time": datetime.now().isoformat()})

if __name__ == "__main__":
    print("🚀 MarketPulse API running at http://localhost:5000")
    app.run(debug=True, port=5000)
