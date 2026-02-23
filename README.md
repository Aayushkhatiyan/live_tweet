# 🧠 Live Tweet Sentiment Analysis
### Samsung Innovation Campus Hackathon | A Production-Grade NLP System

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black)](https://nextjs.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 🚀 What Makes This Different

> Most GitHub sentiment projects: text → positive/negative. **This system goes far beyond.**

| Feature | This Project | Typical GitHub Project |
|---|---|---|
| Sentiment classes | 3-class (pos/neg/neu) | 2-class (pos/neg) |
| Emotion analysis | ✅ 8-class Plutchik wheel | ❌ |
| Sarcasm detection | ✅ With polarity inversion | ❌ |
| Geolocation heatmap | ✅ Country-level bubbles | ❌ |
| Topic clustering | ✅ BERTopic real-time | ❌ |
| Drift alerting | ✅ EWMA z-score alerts | ❌ |
| Live WebSocket feed | ✅ | Batch CSV only |
| Demo mode (no API key) | ✅ 100+ curated tweets | ❌ |

---

## 🏗️ Architecture

```
Twitter v2 Stream API (or Mock Replay)
        │
        ▼
┌─────────────────────┐
│   4-Stage ML Pipeline│
│  ① VADER (1ms)      │
│  ② DistilBERT       │
│  ③ RoBERTa Emotion  │
│  ④ Sarcasm Detector │
│  ⑤ Weighted Ensemble│
└─────────────────────┘
        │
    ┌───┴──────────────┐
    │  Analytics Layer  │
    │  BERTopic Topics  │
    │  Geo Aggregator   │
    │  Drift Detector   │
    └───────────────────┘
        │
   FastAPI + WebSocket
        │
   Next.js Dashboard
```

---

## ⚡ Quick Start (5 Minutes)

### Option A: Docker (recommended)
```bash
# 1. Copy environment file
cp backend/.env.example backend/.env
# USE_MOCK_STREAM=true is set by default — no Twitter API key needed!

# 2. Launch everything
docker-compose up --build

# 3. Open dashboard
open http://localhost:3000
```

### Option B: Manual (development)
```bash
# Terminal 1 — Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn api.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

---

## 🔑 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `USE_MOCK_STREAM` | `true` | Use curated dataset (no API key needed) |
| `TWITTER_BEARER_TOKEN` | — | Twitter v2 API token (if live mode) |
| `MODEL_DEVICE` | `cpu` | `cpu` or `cuda` |
| `MOCK_STREAM_DELAY_MS` | `800` | ms between mock tweet emissions |
| `DRIFT_THRESHOLD` | `2.5` | Z-score to trigger drift alert |

---

## 🧪 Running Tests

```bash
cd backend
pip install pytest pytest-asyncio httpx
pytest tests/ -v
```

---

## 🎓 Fine-Tuning (Optional)

```bash
cd backend
python -m models.train.fine_tune --output_dir ./checkpoints/sentiment --epochs 3
# Then set SENTIMENT_MODEL_ID=./checkpoints/sentiment in .env
```

---

## 📁 Project Structure

```
project/
├── backend/
│   ├── data/           # Twitter collector + mock stream + preprocessor
│   ├── models/         # VADER, DistilBERT, Emotion, Sarcasm, Ensemble
│   │   └── train/      # Fine-tuning script
│   ├── analytics/      # BERTopic, GeoAggregator, DriftDetector
│   ├── api/            # FastAPI app + WebSocket + REST routes
│   ├── db/             # SQLAlchemy async ORM
│   └── tests/          # pytest unit + integration tests
├── frontend/
│   ├── app/
│   │   ├── components/ # 7 dashboard components
│   │   ├── page.tsx    # Main dashboard
│   │   └── globals.css # Design system
│   └── hooks/          # useLiveFeed WebSocket hook
└── docker-compose.yml
```

---

## 🎭 Live Demo Tips

1. **Open the dashboard** → watch real-time tweets flow in
2. **Click preset buttons** in the Inject Panel → test sarcasm, anger, joy
3. **Inject 5 negative tweets rapidly** → trigger a drift alert ⚡
4. **Watch the Emotion Radar** animate live as sentiment shifts
5. **Click Export CSV** → download all processed tweet data

---

## 📊 Technical Details

- **Inference latency**: ~120–180ms/tweet on CPU (ensemble of all 4 models)
- **Throughput**: 5–8 tweets/second in mock mode
- **Storage**: SQLite in dev, swap `DATABASE_URL` for PostgreSQL in prod
- **WebSocket**: Auto-reconnect client, broadcasts to unlimited concurrent clients

---

## 👨‍💻 Built With

- [FastAPI](https://fastapi.tiangolo.com/) + [uvicorn](https://www.uvicorn.org/)
- [HuggingFace Transformers](https://huggingface.co/transformers/)
- [BERTopic](https://maartengr.github.io/BERTopic/)
- [VADER Sentiment](https://github.com/cjhutto/vaderSentiment)
- [Next.js 14](https://nextjs.org/) + [Recharts](https://recharts.org/)
- [tweepy](https://www.tweepy.org/) + [SQLAlchemy async](https://docs.sqlalchemy.org/)

---

*Samsung Innovation Campus — Hackathon Project*
