# Giai đoạn 1: Quick Start Guide

## 1️⃣ Installation & Setup (5 phút)

```bash
# Install dependencies
pip install -r requirements.txt

# Train & serialize models (one-time, ~30 seconds)
python -m src.train_models
```

## 2️⃣ Run API Server

```bash
# Start server at http://127.0.0.1:8000
python run_server.py
```

Server outputs:
```
======================================================================
  Starting Anime Recommendation API
  Server: http://127.0.0.1:8000
  Docs: http://127.0.0.1:8000/docs
======================================================================
```

Access Swagger UI: http://127.0.0.1:8000/docs

## 3️⃣ Test API

### Option A: Using curl
```bash
# Health check
curl http://127.0.0.1:8000/health

# Get recommendations
curl -X POST http://127.0.0.1:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"user_id": 3}' \
  -G -d k=10

# Get anime info
curl http://127.0.0.1:8000/anime/5114
```

### Option B: Using demo script
```bash
python demo_api.py
```

### Option C: Using pytest
```bash
python -m pytest test_api.py -v
```

## 4️⃣ Validate System

```bash
python validate_system.py
```

Output shows:
- Model loading time
- System structure validation
- Performance metrics (~1ms latency)
- Memory usage (~65MB)

## 📊 Expected Results

| Metric | Value |
|--------|-------|
| Model Load Time | ~0.2s |
| Latency/Request | ~1ms |
| Memory Usage | ~65MB |
| Users | 41,425 |
| Anime | 12,294 |
| Candidate Pool | 1,000 |

## 🏗️ Architecture

```
Input: user_id
  ↓
Load User History
  ↓
Compute Content-Based Score (Text+Genre)
Compute CF Score (SVD)
  ↓
Hybrid: 0.65*content + 0.35*cf
  ↓
Filter out seen items
  ↓
Return Top-K recommendations
```

## 📂 Key Files

- `src/main.py` — FastAPI server
- `src/train_models.py` — Training pipeline
- `src/config.py` — All hyperparameters
- `test_api.py` — Test suite
- `demo_api.py` — Demo script
- `validate_system.py` — Performance validation
- `STAGE1_README.md` — Full documentation

## 🔍 Troubleshooting

| Problem | Solution |
|---------|----------|
| "Models not found" | Run `python -m src.train_models` |
| Port 8000 in use | Change PORT in `src/config.py` |
| User not found (404) | Check `models/metadata.pkl` for valid users |

## ✅ What's Working

- [x] Data loading & filtering (7.8M → 4.77M records)
- [x] SVD model training (150 factors, 40 epochs)
- [x] Text embeddings (384D, TF-IDF + SVD)
- [x] Genre similarity computation
- [x] Model serialization & loading (~0.2s)
- [x] Hybrid scoring (CF + content-based)
- [x] FastAPI server with 3 endpoints
- [x] Performance: ~1ms per recommendation
- [x] Unit tests (5/5 passing)

## 📈 Next: Giai đoạn 2

- Frontend (React)
- End-to-end integration
- Cold-start handling for new users

---
**Status**: ✅ Complete and ready for Giai đoạn 2
