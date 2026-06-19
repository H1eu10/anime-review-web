# Giai đoạn 2 — End-to-End Setup Guide

Complete instructions to set up and run the anime recommendation system (backend + frontend).

---

## 📋 Prerequisites

- **Python 3.9+** (with pip)
- **Node.js 16+** (with npm)
- **Git** (optional, for cloning)

**Verify installation:**

```bash
python --version    # Should be 3.9+
node --version      # Should be 16+
npm --version       # Should be 8+
```

---

## 🔧 Backend Setup (FastAPI)

### Step 1: Install Dependencies

From project root:

```bash
pip install -r requirements.txt
```

**Note**: First time will take 2-3 minutes downloading packages.

**Verify**: 
```bash
python -c "import fastapi; print('FastAPI OK')"
```

### Step 2: Check Models Exist

Models should be in `models/` directory from Giai đoạn 1:

```bash
ls -la models/
# Should show:
#   svd_model.pkl (28 MB)
#   text_embeddings.npz (37 MB)
#   metadata.pkl (107 MB)
```

If missing, train models:

```bash
python -m src.train_models
# Takes ~30-60 seconds
```

### Step 3: Start Backend Server

```bash
python run_server.py
```

**Expected output:**

```
=======================================================
  AniRec — Anime Recommendation API
  http://127.0.0.1:8000
  Docs: http://127.0.0.1:8000/docs
=======================================================
INFO:     Started server process [12345]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

**Keep this terminal running** — don't close it while testing frontend.

### Step 4: Verify Backend Works

Open new terminal and test:

```bash
# Health check
curl http://127.0.0.1:8000/health

# Should return:
# {"status":"ok","models_loaded":true,"users_count":41425,"anime_count":12294}
```

Or open browser: http://127.0.0.1:8000/docs (Swagger UI)

---

## 🎨 Frontend Setup (React)

### Step 1: Install Dependencies

From project root:

```bash
cd frontend
npm install
```

**Note**: Takes 2-3 minutes. Creates `node_modules/` folder (~300 MB).

### Step 2: Configure Environment

```bash
cp .env.example .env.local
```

Edit `.env.local` if needed (default should work):

```
VITE_API_URL=http://127.0.0.1:8000
```

### Step 3: Start Development Server

```bash
npm run dev
```

**Expected output:**

```
  VITE v4.4.5  ready in 234 ms

  ➜  Local:   http://localhost:5173/
  ➜  press h + enter to show help
```

### Step 4: Open in Browser

Open http://localhost:5173 in your browser.

**You should see**: AniRec homepage with mode selector (user / cold-start).

---

## ✅ Testing & Verification

### Test 1: Health Check

```bash
curl http://127.0.0.1:8000/health | python -m json.tool
```

**Expected response:**
```json
{
  "status": "ok",
  "models_loaded": true,
  "users_count": 41425,
  "anime_count": 12294
}
```

### Test 2: Existing User Recommendations

```bash
curl -X POST http://127.0.0.1:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"user_id": 3}' \
  -G -d "k=5" | python -m json.tool
```

**Expected**: Top-5 recommendations with scores

### Test 3: Cold-Start Recommendations

```bash
curl -X POST http://127.0.0.1:8000/recommend/cold-start \
  -H "Content-Type: application/json" \
  -d '{"anime_ids": [5114, 32281, 28977]}' | python -m json.tool
```

**Expected**: Recommendations based on content similarity

### Test 4: Search Anime

```bash
curl "http://127.0.0.1:8000/anime?q=Naruto&page=1&page_size=5" | python -m json.tool
```

**Expected**: 5 anime matching "Naruto"

### Test 5: Anime Detail

```bash
curl http://127.0.0.1:8000/anime/5114 | python -m json.tool
```

**Expected**: Metadata for anime ID 5114 (Fullmetal Alchemist: Brotherhood)

### Test 6: Frontend UI (In Browser)

**Page**: http://localhost:5173

**Test flow**:

1. **Homepage loads** ✓
2. **Mode selector visible** (I'm in the dataset / I'm a new user) ✓
3. **User mode**:
   - Enter user ID: `3`
   - Click "✨ Get Recommendations"
   - See top-10 anime cards with scores ✓
4. **Cold-start mode**:
   - Click "I'm a new user"
   - Search for anime: "Fullmetal"
   - Click to select anime
   - Submit with 5+ selections
   - See recommendations ✓
5. **Search page** (click navbar):
   - Search: "Gintama"
   - See results with pagination
   - Click anime card → detail page ✓
6. **Detail page**:
   - See anime info (name, genre, rating, members)
   - Breadcrumbs working ✓

---

## 🧪 Backend Unit Tests

```bash
# From project root
python -m pytest test_api.py -v
```

**Expected**: 5 tests pass

```
test_api.py::test_health_check PASSED
test_api.py::test_recommend_valid_user PASSED
test_api.py::test_recommend_invalid_user PASSED
test_api.py::test_get_anime_info PASSED
test_api.py::test_recommend_top_k PASSED

======================== 5 passed ✅
```

---

## 🚨 Troubleshooting

### Backend won't start

**Problem**: Error when running `python run_server.py`

**Solutions**:
1. Check Python version: `python --version` (needs 3.9+)
2. Reinstall dependencies: `pip install --upgrade -r requirements.txt`
3. Check models exist: `ls models/` (should have 3 files)
4. Try port: `lsof -i :8000` (something else using port 8000?)

---

### Frontend won't start

**Problem**: Error when running `npm run dev`

**Solutions**:
1. Check Node version: `node --version` (needs 16+)
2. Clear node_modules: `rm -rf node_modules && npm install`
3. Check `.env.local` is created
4. Check backend is running on port 8000

---

### "Cannot reach API" in frontend

**Problem**: Frontend shows error when trying to get recommendations

**Solutions**:
1. Verify backend is running: `curl http://127.0.0.1:8000/health`
2. Check `.env.local` has correct `VITE_API_URL`
3. Check browser DevTools Network tab for actual error
4. Restart backend if needed

---

### "User not found" when testing

**Problem**: Getting 404 when submitting user ID

**Solution**: User must be in training data. Try:
- User ID 3, 5, 7, 11, 14 (known to exist)
- Or use cold-start mode instead

---

### Models taking too long to load

**Problem**: Server startup slow or frontend requests hang

**Solution**:
- First load is slower (~0.2s for models)
- Subsequent requests are fast (~1ms)
- If very slow, check CPU/memory usage

---

### CORS errors in browser console

**Problem**: "Access to XMLHttpRequest blocked by CORS policy"

**Solution**:
1. Check backend CORS config in `src/main.py`
2. Verify frontend URL is in `allow_origins`
3. Restart backend after changes

---

## 📚 API Documentation

After backend starts, view interactive API docs:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

Try requests directly in Swagger UI!

---

## 📝 Directory Structure After Setup

```
Diplom/
├── backend components/
│   ├── src/               # Python backend
│   ├── models/            # Serialized models
│   ├── requirements.txt
│   └── run_server.py
│
├── frontend/
│   ├── src/               # React components
│   ├── node_modules/      # Dependencies (auto-created)
│   ├── .env.local         # Your local config
│   ├── package.json
│   └── vite.config.js
│
├── STAGE2_SETUP.md        # This file
├── STAGE2_QUICK_FIXES.md  # What was fixed
└── STAGE2_REVIEW.md       # Technical review
```

---

## ✨ What's Working

After setup completes, you have:

✅ **Backend API** serving recommendations from trained models
✅ **Frontend UI** for browsing, searching, and getting recommendations
✅ **Two recommendation modes**:
   - Hybrid (CF + content) for known users
   - Content-based for new users (cold-start)
✅ **End-to-end integration** from UI to ML models
✅ **Error handling** at all levels

---

## 🎯 Next Steps (Giai đoạn 3)

Once verified working, the system is ready for:

1. **Feedback Loop** — Log user interactions (clicks, ratings)
2. **Online Metrics** — Track CTR, conversion, user satisfaction
3. **Model Retraining** — Periodically update models with new feedback
4. **Deployment** — Move to staging/production environment

---

## 📞 Support

**Backend issues**: Check `src/main.py` and backend logs
**Frontend issues**: Check browser DevTools (F12) Console tab
**API issues**: Test with curl or Swagger UI at http://127.0.0.1:8000/docs

---

## ✅ Checklist

Before declaring Giai đoạn 2 complete:

- [ ] Backend starts without errors
- [ ] Models load successfully (0.2s)
- [ ] All 5 API tests pass
- [ ] Frontend npm install completes
- [ ] Frontend dev server starts
- [ ] Homepage loads in browser
- [ ] User recommendations work
- [ ] Cold-start wizard works
- [ ] Search/browse works
- [ ] No console errors

If all checked ✅ → **Giai đoạn 2 is complete and ready for Giai đoạn 3!**

---

**Status**: ✅ All 5 issues fixed & documented
**Time to setup**: ~15 minutes (first time)
**Ready for**: Demo, code review, staging deployment
