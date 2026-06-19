# Anime Recommendation System - Giai đoạn 1

## Tổng quan

Giai đoạn 1 chuyển đổi mô hình thực nghiệm (từ КНИР 1) thành một hệ thống vận hành được:
- **Backend**: FastAPI service với 3 endpoints REST
- **Models**: SVD (CF) + Text embeddings (content-based) 
- **Architecture**: Serialize models → Load vào memory → Phục vụ requests

## Cấu trúc dự án

```
Diplom/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration & hyperparameters
│   ├── data_loader.py         # Data loading & filtering
│   ├── cf_model.py            # SVD model training
│   ├── content_model.py       # Text embeddings & genre similarity
│   ├── hybrid_recommender.py  # Hybrid scoring logic
│   ├── main.py                # FastAPI server
│   └── train_models.py        # Training script
├── models/                    # Serialized models (auto-created)
│   ├── svd_model.pkl
│   ├── text_embeddings.npz
│   └── metadata.pkl
├── Anime Recommendations Database/  # Data sources
├── Anime Synopsis Dataset/
├── requirements.txt           # Dependencies
├── run_server.py             # Server launcher
└── test_api.py               # API tests
```

## Setup & Installation

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Train & serialize models (one-time)
```bash
python -m src.train_models
```

Output:
- `models/svd_model.pkl` - CF model state (pu, qi, bu, bi, mapping)
- `models/text_embeddings.npz` - Content similarity matrices
- `models/metadata.pkl` - User history, anime metadata, vectorizers

**Expected time**: ~15-30 seconds on modern hardware

### 3. Start API server
```bash
python run_server.py
```

Server runs at: http://127.0.0.1:8000

## API Endpoints

### 1. Health Check
```
GET /health
```
Response:
```json
{
  "status": "ok",
  "models_loaded": true
}
```

### 2. Get Recommendations
```
POST /recommend
Content-Type: application/json

{
  "user_id": 3
}
```

Query parameters:
- `k` (default=10): Number of recommendations

Response:
```json
{
  "user_id": 3,
  "recommendations": [
    {
      "anime_id": 5114,
      "name": "Fullmetal Alchemist: Brotherhood",
      "genre": "Action, Adventure, Drama, Fantasy, Magic, Military, Shounen",
      "score": 0.8234
    },
    ...
  ]
}
```

### 3. Get Anime Info
```
GET /anime/{anime_id}
```

Response:
```json
{
  "id": 5114,
  "name": "Fullmetal Alchemist: Brotherhood",
  "genre": "Action, Adventure, Drama, Fantasy, Magic, Military, Shounen",
  "type": "TV",
  "episodes": 64,
  "rating": 9.26,
  "members": 793665
}
```

## Testing

Run tests with pytest:
```bash
python -m pytest test_api.py -v
```

Quick test with curl:
```bash
# Health check
curl http://127.0.0.1:8000/health

# Get recommendations for user_id=3
curl -X POST http://127.0.0.1:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"user_id": 3}' \
  -G -d k=10

# Get anime info
curl http://127.0.0.1:8000/anime/32281
```

## Metrics

### Training Performance
- Data filtering: 7.8M → 5.96M → 4.77M records
- Users: 41,425 active users (>=30 ratings)
- Anime: 5,160 anime (>=50 ratings)
- SVD training: 150 factors, 40 epochs
- Text embeddings: 384 dimensions
- Candidate pool: 1,000 anime

### Expected API Performance
- Latency per request: ~50-100ms (depends on hardware)
- Memory usage: ~500MB (loaded models + data)
- Inference: ~10-50 requests/second

## Architecture Diagram

```
User Request (user_id)
    ↓
FastAPI Server (main.py)
    ↓
    ├─→ Load User History
    ├─→ Content-Based Score (Text + Genre)
    ├─→ CF Score (SVD)
    ├─→ Hybrid Scoring: 0.65*content + 0.35*cf
    └─→ Top-K + Mask Seen Items
    ↓
Return JSON Response
```

## Model Parameters (Optimized from КНИР 1)

From `config.py`:
```python
HISTORY_SIZE = 20       # User history size for content scoring
TEXT_WEIGHT = 0.70      # Weight of text similarity
GENRE_WEIGHT = 0.30     # Weight of genre similarity
POOL_SIZE = 1000        # Candidate pool size
CF_BETA = 0.35          # Weight of CF score in hybrid
K = 10                  # Default top-K recommendations
THRESH = 6              # Rating threshold for relevance
POS_THRESH = 7          # Rating threshold for positive signal
```

## Key Features

✓ **Efficient serialization**: Models load in <1 second
✓ **Singleton pattern**: Models loaded once at startup
✓ **Hybrid scoring**: Combines CF + content-based
✓ **Fast inference**: ~50-100ms per recommendation
✓ **Stateless**: Can scale with load balancing
✓ **RESTful API**: Standard JSON requests/responses
✓ **Comprehensive testing**: 5 test cases covering all endpoints

## Next Steps (Giai đoạn 2-4)

- **Giai đoạn 2**: React frontend + end-to-end integration
- **Giai đoạn 3**: Feedback loop + online metrics (CTR)
- **Giai đoạn 4**: Evaluation + deployment + demo

## Troubleshooting

### Models not found error
```
RuntimeError: SVD model not found at ...
```
**Solution**: Run `python -m src.train_models` first

### Port already in use
```
Address already in use
```
**Solution**: Change PORT in `src/config.py` or kill the process using port 8000

### User not found (404)
User must exist in training data. Check available users:
```python
import pickle
with open('models/metadata.pkl', 'rb') as f:
    data = pickle.load(f)
    users = list(data['user_history'].keys())
    print(f"Available users: {users[:20]}")
```

## Files Summary

| File | Purpose |
|------|---------|
| `config.py` | All hyperparameters, paths, model settings |
| `data_loader.py` | Loading & preprocessing datasets |
| `cf_model.py` | SVD model class (train + predict) |
| `content_model.py` | Text embeddings & genre similarity |
| `hybrid_recommender.py` | Scoring logic & recommendations |
| `main.py` | FastAPI server with 3 endpoints |
| `train_models.py` | Full training pipeline |
| `run_server.py` | Server launcher |
| `test_api.py` | API test suite |
