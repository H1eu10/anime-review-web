# AniRec Frontend

React + Vite frontend for the anime recommendation system (КНИР 2, Giai đoạn 2).

## ✨ Features

- **Dual mode**: Search for existing user ID or start cold-start for new users
- **Cold-start wizard**: Pick 5-10 favorite anime → get content-based recommendations
- **Search/browse**: Full anime database search with genre and type filters
- **Pagination**: Browse through thousands of anime with smooth pagination
- **Detail pages**: View comprehensive anime information (rating, members, genre, type, episodes)
- **Responsive design**: Works on desktop, tablet, and mobile

---

## 🚀 Quick Start

### Prerequisites

- Node.js 16+
- Backend running at `http://127.0.0.1:8000` (see main README)

### Installation

```bash
cd frontend
npm install
```

### Configuration

Create `.env.local` in the frontend directory:

```bash
cp .env.example .env.local
```

Edit `.env.local` if your backend is running on a different URL:

```
VITE_API_URL=http://127.0.0.1:8000
```

### Development

```bash
npm run dev
```

- Runs at: http://localhost:5173
- Hot reload enabled
- Open DevTools: F12

### Build for Production

```bash
npm run build        # Build to dist/
npm run preview      # Preview production build locally
```

---

## 📁 Project Structure

```
frontend/
├── src/
│   ├── pages/                 # Page components
│   │   ├── HomePage.jsx       # Home with dual mode + cold-start
│   │   ├── SearchPage.jsx     # Search + browse with filters
│   │   └── AnimePage.jsx      # Anime detail page
│   │
│   ├── components/            # Reusable components
│   │   ├── Navbar.jsx         # Navigation header
│   │   ├── AnimeCard.jsx      # Anime card (grid/list)
│   │   ├── ColdStartWizard.jsx # Multi-step cold-start flow
│   │   ├── GenreFilter.jsx    # Genre/type filter widget
│   │   ├── LoadingSpinner.jsx # Loading states
│   │   └── ErrorBoundary.jsx  # Error handling
│   │
│   ├── api/
│   │   └── client.js          # Axios API client
│   │
│   ├── utils/
│   │   └── helpers.js         # Utility functions
│   │
│   ├── App.jsx                # Root app component
│   ├── main.jsx               # Entry point
│   └── index.css              # Global styles
│
├── public/                    # Static assets
├── index.html                 # HTML template
├── package.json               # Dependencies
├── vite.config.js             # Vite configuration
├── .env.example               # Environment template
└── .eslintrc.cjs              # Linting rules
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend API URL |

### Development Server (vite.config.js)

- Port: 5173
- CORS: Configured for localhost
- Proxy: Optional API proxy (commented out)

---

## 📡 API Integration

The frontend connects to backend endpoints:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Health check |
| `/recommend` | POST | Hybrid recommendations (known users) |
| `/recommend/cold-start` | POST | Content-based recommendations (new users) |
| `/anime/{id}` | GET | Anime metadata |
| `/anime` | GET | Search/browse anime |

See `src/api/client.js` for request/response handling.

---

## 🎯 How It Works

### For Existing Users

1. User enters their ID
2. Frontend sends: `POST /recommend` with `user_id`
3. Backend returns: Top-10 hybrid (CF + content) recommendations
4. Display: Results with scores, ratings, genre

### For New Users (Cold-start)

1. User picks 5-10 favorite anime using wizard
2. Frontend searches: `GET /anime?q=query`
3. User selects anime they like
4. Frontend sends: `POST /recommend/cold-start` with `anime_ids`
5. Backend returns: Top-10 content-based recommendations
6. Display: Results (no CF since user is new)

### Search/Browse

1. User enters search query + optional filters
2. Frontend sends: `GET /anime?q=query&genre=...&type=...&page=1`
3. Backend returns: Paginated results (sorted by popularity)
4. Display: Anime grid with pagination controls

---

## 🧪 Testing

### Frontend Development

Use browser DevTools:

```javascript
// Test API client in console
import { getRecommendations, getColdStartRecommendations } from './api/client'

// Known user recommendations
getRecommendations(3, 10).then(data => console.log(data))

// Cold-start recommendations
getColdStartRecommendations([5114, 32281, 28977]).then(data => console.log(data))
```

### Manual Testing Checklist

- [ ] Home page loads
- [ ] Mode selector works (user/cold-start toggle)
- [ ] User mode: Enter ID → Get recommendations
- [ ] Error message for invalid user ID
- [ ] Cold-start: Search anime, select 5+, get recommendations
- [ ] Search page: Search, filter by genre/type, paginate
- [ ] Detail page: Click anime card → Show details
- [ ] Breadcrumbs: Navigation working
- [ ] Loading spinners: Show while fetching
- [ ] Error boundary: Check console for uncaught errors

---

## 🚨 Troubleshooting

### "Cannot reach API"

**Problem**: Frontend can't connect to backend

**Solutions**:
1. Check backend is running: `python run_server.py`
2. Check `.env.local` `VITE_API_URL` matches backend URL
3. Check CORS allowed origins in `src/main.py`
4. In DevTools Network tab, check API requests for errors

### "CORS error"

**Problem**: Browser blocks requests due to CORS policy

**Solution**: Backend has CORS configured for `localhost:5173`. If you use different port:
1. Update `src/main.py` CORS origins
2. Restart backend

### "React error in console"

**Problem**: Component crashes and shows error boundary

**Solution**:
1. Check console for detailed error message
2. Try "Try Again" button
3. Or go back to home page

### "Slow page loads"

**Problem**: Pages take too long to load

**Solutions**:
1. Check API latency: DevTools Network tab
2. Ensure backend models are trained (see giai đoạn 1)
3. Check browser dev mode isn't running heavy profilers

---

## 📚 Resources

- [React Docs](https://react.dev)
- [Vite Docs](https://vitejs.dev)
- [Axios Docs](https://axios-http.com)
- [React Router Docs](https://reactrouter.com)

---

## 🤝 Contributing

When adding features:
1. Keep components small and focused
2. Use React hooks (useState, useEffect, useCallback)
3. Handle loading and error states
4. Test in multiple browsers
5. Check mobile responsiveness

---

## 📝 Notes

- No TypeScript (pure JavaScript for simplicity)
- No state management library (React hooks sufficient for current scope)
- CSS is vanilla (no CSS-in-JS library)
- Assets: Inline SVGs for icons (no image files needed)

---

**Status**: ✅ Giai đoạn 2 Complete

See `STAGE2_SETUP.md` for end-to-end setup instructions including backend.
