# MarketPulse — Setup Guide / సెటప్ గైడ్

## Quick Start (5 minutes)

### Step 1 — Run the Python Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your values (optional for demo)
python app.py
```

Server starts at: http://localhost:5000

### Step 2 — Open the Frontend

Open `frontend/index.html` in your browser.
Or use a local server:
```bash
cd frontend
python -m http.server 5500
# Then open: http://localhost:5500
```

### Step 3 — Login

- Username: **demo**
- Password: **demo123**

### Step 4 — Connect Live Stock Data (Free)

1. Visit https://www.alphavantage.co/support/#api-key
2. Get your free API key (30 seconds, no credit card)
3. Paste it in the yellow box on the Market tab
4. Click "Connect Live"

---

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | /api/auth/register | Create account |
| POST | /api/auth/login | Login, get JWT token |
| GET | /api/auth/me | Get current user |
| GET | /api/stocks/quote/:symbol | Live stock quote |
| GET | /api/stocks/history/:symbol | Price history |
| GET | /api/stocks/search?q= | Search symbols |
| GET/POST | /api/portfolio | Portfolio CRUD |
| GET/POST | /api/watchlist | Watchlist CRUD |
| GET/POST | /api/alerts | Price alerts |
| GET | /api/admin/users | All users (admin only) |

---

## తెలుగు గైడ్ (Telugu Guide)

### దశ 1 — Python బ్యాకెండ్ రన్ చేయండి

```bash
cd backend
pip install -r requirements.txt
python app.py
```

సర్వర్ ఇక్కడ మొదలవుతుంది: http://localhost:5000

### దశ 2 — ఫ్రంటెండ్ తెరవండి

`frontend/index.html` ను మీ బ్రౌజర్‌లో తెరవండి.

### దశ 3 — లాగిన్ చేయండి

- వినియోగదారు పేరు: **demo**
- పాస్‌వర్డ్: **demo123**

### దశ 4 — తెలుగు భాష ఎంచుకోండి

పైన కుడి వైపున **"తె"** బటన్ క్లిక్ చేయండి.

---

## Features / ఫీచర్లు

✅ Login / Logout — లాగిన్ / లాగ్ అవుట్
✅ Register new users — కొత్త ఖాతా తెరవండి
✅ Real-time stock prices — రియల్-టైమ్ స్టాక్ ధరలు
✅ Price charts (1D/5D/1M/3M) — ధర చార్ట్‌లు
✅ Portfolio tracker — పోర్ట్‌ఫోలియో ట్రాకర్
✅ Price alerts — ధర హెచ్చరికలు
✅ Admin user management — నిర్వాహకుడు
✅ Telugu + English UI — తెలుగు + ఆంగ్లం
✅ AI Chatbot assistance — AI చాట్‌బాట్
✅ Secure JWT authentication — భద్రమైన లాగిన్
✅ SQLite database — డేటాబేస్

---

## Cost / ఖర్చు

| Component | Cost |
|-----------|------|
| Python Flask | Free / ఉచితం |
| Alpha Vantage API | Free (25 req/day) / ఉచితం |
| SQLite Database | Free / ఉచితం |
| Frontend | Free / ఉచితం |
| **Total** | **$0 / ₹0** |
