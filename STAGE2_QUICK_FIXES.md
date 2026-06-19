# Giai đoạn 2 — Quick Fix Guide

## Summary of Review

Giai đoạn 2 được triển khai rất tốt! Cold-start endpoint **hoạt động hoàn hảo** (đã kiểm chứng end-to-end). Chỉ cần 4-5 minor fixes để hoàn thiện.

**Tất cả tests đã pass**:
- ✅ Cold-start wizard works
- ✅ Search endpoint works  
- ✅ Anime detail page works
- ✅ API integration solid

---

## Issues to Fix (5 total)

### 1. **API URL Hardcoded** (CRITICAL)

**Why important**: Won't work when deployed or if backend runs on different port.

**Fix location**: `frontend/src/api/client.js`

```javascript
// BEFORE:
const BASE_URL = 'http://127.0.0.1:8000'

// AFTER:
const BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
```

**Also create**: `frontend/.env.example`
```
VITE_API_URL=http://127.0.0.1:8000
```

**And**: `frontend/.env.local` (in .gitignore)
```
VITE_API_URL=http://127.0.0.1:8000
```

---

### 2. **Search Endpoint Validation** (MEDIUM)

**Why important**: Prevent potential DoS or memory issues from huge page requests.

**Fix location**: `src/main.py`, line ~354

```python
# BEFORE:
page: int = Query(1, ge=1, description="Page number"),
page_size: int = Query(20, ge=1, le=100, description="Results per page"),

# AFTER:
page: int = Query(1, ge=1, le=10000, description="Page number (max 10000)"),
page_size: int = Query(20, ge=1, le=100, description="Results per page (max 100)"),
```

---

### 3. **Add Error Boundary** (MEDIUM)

**Why important**: Graceful error handling if components crash.

**Create new file**: `frontend/src/components/ErrorBoundary.jsx`

```javascript
import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, info) {
    console.error('Error caught:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="page">
          <div className="container">
            <div className="empty-state">
              <span className="icon">😢</span>
              <h2>Something went wrong</h2>
              <p>{this.state.error?.message || 'Unexpected error'}</p>
              <button className="btn btn-primary" onClick={() => window.location.reload()}>
                Reload Page
              </button>
            </div>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
```

**Update**: `frontend/src/App.jsx`

```javascript
import ErrorBoundary from './components/ErrorBoundary'

export default function App() {
  return (
    <ErrorBoundary>
      <Navbar />
      <Routes>
        ...
      </Routes>
    </ErrorBoundary>
  )
}
```

---

### 4. **Create Frontend README** (MEDIUM)

**Create**: `frontend/README.md`

```markdown
# AniRec Frontend

React + Vite frontend for the anime recommendation system.

## Setup

```bash
cd frontend
npm install
```

## Development

```bash
npm run dev
```

Runs at http://localhost:5173

## Configuration

Create `.env.local`:
```
VITE_API_URL=http://127.0.0.1:8000
```

## Building

```bash
npm run build  # Creates dist/
npm run preview  # Preview production build
```

## Features

- **Dual mode**: Search for existing user ID or cold-start for new users
- **Cold-start wizard**: Pick 5-10 favorite anime → get recommendations
- **Search/browse**: Full anime database search with genre/type filters
- **Detail pages**: View anime info (rating, members, genre)

## API

Backend must be running at `VITE_API_URL`.

See `/docs` for API documentation.
```

---

### 5. **Create Setup Instructions** (HIGH)

**Create**: `STAGE2_SETUP.md`

```markdown
# Giai đoạn 2 — End-to-End Setup

## Prerequisites

- Python 3.9+
- Node.js 16+ (for frontend)
- Models trained (from Stage 1)

## Backend Setup

```bash
# From project root
pip install -r requirements.txt

# Start server
python run_server.py
```

Runs at http://127.0.0.1:8000

API docs: http://127.0.0.1:8000/docs

## Frontend Setup

```bash
cd frontend
npm install

# Create .env.local
echo "VITE_API_URL=http://127.0.0.1:8000" > .env.local

# Start dev server
npm run dev
```

Runs at http://localhost:5173

## Testing

### Backend Tests
```bash
python -m pytest test_api.py -v
```

### API Calls (curl)

**Cold-start**:
```bash
curl -X POST http://127.0.0.1:8000/recommend/cold-start \
  -H "Content-Type: application/json" \
  -d '{"anime_ids": [5114, 32281, 28977]}'
```

**Search**:
```bash
curl "http://127.0.0.1:8000/anime?q=Naruto&page=1"
```

**Known user**:
```bash
curl -X POST http://127.0.0.1:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"user_id": 3}' \
  -G -d "k=10"
```

## Troubleshooting

**Frontend can't reach API**:
- Check `.env.local` VITE_API_URL
- Ensure backend is running on port 8000
- Check CORS allowed origins in `src/main.py`

**Models not found**:
- Run `python -m src.train_models`
- Check `models/` directory has:
  - `svd_model.pkl`
  - `text_embeddings.npz`
  - `metadata.pkl`
```

---

## Priority Order

1. **Fix API URL** (5 min) — Required for any deployment
2. **Add Error Boundary** (10 min) — Better UX
3. **Search Validation** (5 min) — Security
4. **Create READMEs** (20 min) — Documentation
5. **Test cold-start again** (5 min) — Verify everything works

---

## Estimated Time

- **All fixes**: ~45 minutes
- **Testing**: ~15 minutes
- **Total**: ~1 hour

---

## After Fixes

Once completed:

✅ Code review pass
✅ Ready for Giai đoạn 3
✅ Can be deployed
✅ Documented

**Checklist after fixes**:
- [ ] API URL uses env var
- [ ] Search has bounds validation
- [ ] Error boundary in place
- [ ] Frontend README created
- [ ] Setup guide created
- [ ] All features tested
- [ ] Cold-start still works

---

**Good news**: The hard part (cold-start implementation) is already done and working!
Just need polish & documentation. 🎉
