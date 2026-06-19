import { useState } from 'react'
import AnimeCard from '../components/AnimeCard'
import ColdStartWizard from '../components/ColdStartWizard'
import { SkeletonGrid } from '../components/LoadingSpinner'
import { getRecommendations, submitFeedback } from '../api/client'
import './HomePage.css'

const MODE_NONE      = 'none'
const MODE_USER      = 'user'
const MODE_COLDSTART = 'coldstart'

export default function HomePage() {
  const [mode,   setMode]   = useState(MODE_NONE)
  const [userId, setUserId] = useState('')
  const [recs,   setRecs]   = useState([])
  const [source, setSource] = useState('')
  const [requestId, setRequestId] = useState(null)
  const [activeUserId, setActiveUserId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState(null)

  async function handleUserSubmit(e) {
    e.preventDefault()
    const id = parseInt(userId, 10)
    if (!id) return
    setLoading(true)
    setError(null)
    setRecs([])
    setRequestId(null)
    try {
      const data = await getRecommendations(id, 10)
      setRecs(data.recommendations)
      setSource(data.source)
      setRequestId(data.request_id)
      setActiveUserId(id)
      localStorage.setItem('animeRecUserId', String(id))
      if (data.request_id) localStorage.setItem('animeRecRequestId', data.request_id)
    } catch (err) {
      const detail = err.response?.data?.detail || 'Request failed'
      setError(detail)
    } finally {
      setLoading(false)
    }
  }

  function handleColdStartComplete(data) {
    setRecs(data.recommendations)
    setSource(data.source || 'content_based')
    setRequestId(data.request_id || null)
    setActiveUserId(null)
    localStorage.removeItem('animeRecUserId')
    if (data.request_id) localStorage.setItem('animeRecRequestId', data.request_id)
    setMode(MODE_NONE)
  }

  function handleRecommendationOpen(anime) {
    const animeId = anime.anime_id ?? anime.id
    submitFeedback({
      userId: activeUserId,
      animeId,
      action: 'click',
      requestId,
    }).catch(() => {})
  }

  return (
    <div className="page">
      <div className="container">

        {/* ── Hero ── */}
        <section className="hero fade-in">
          <div className="hero-badge">
            <span className="badge">AI-Powered</span>
          </div>
          <h1 className="hero-title">
            Discover Anime<br />
            <span className="gradient-text">Made for You</span>
          </h1>
          <p className="hero-subtitle">
            Hybrid recommender combining collaborative filtering + content similarity.<br />
            Trained on 6M+ ratings from 41,000 users.
          </p>

          {/* Mode selector */}
          <div className="mode-selector">
            <button
              id="btn-mode-user"
              className={`mode-btn ${mode === MODE_USER ? 'active' : ''}`}
              onClick={() => { setMode(MODE_USER); setRecs([]); setError(null) }}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                <circle cx="12" cy="7" r="4"/>
              </svg>
              I'm in the dataset
            </button>
            <button
              id="btn-mode-coldstart"
              className={`mode-btn ${mode === MODE_COLDSTART ? 'active' : ''}`}
              onClick={() => { setMode(MODE_COLDSTART); setRecs([]); setError(null) }}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
              </svg>
              I'm a new user
            </button>
          </div>
        </section>

        {/* ── User ID form ── */}
        {mode === MODE_USER && (
          <section className="user-form-section fade-in">
            <form className="user-form" onSubmit={handleUserSubmit}>
              <div className="user-form-inner">
                <div className="input-wrap">
                  <label htmlFor="user-id-input" className="input-label">
                    Enter your User ID
                  </label>
                  <input
                    id="user-id-input"
                    type="number"
                    placeholder="e.g. 12345"
                    value={userId}
                    onChange={e => setUserId(e.target.value)}
                    min="1"
                    required
                  />
                  <span className="input-hint">
                    Try any user ID from 1 to 73,516
                  </span>
                </div>
                <button
                  id="get-recs-btn"
                  type="submit"
                  className="btn btn-primary"
                  disabled={loading || !userId}
                >
                  {loading ? 'Loading…' : '✨ Get Recommendations'}
                </button>
              </div>

              {error && (
                <div className="form-error">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle cx="12" cy="12" r="10"/>
                    <line x1="12" y1="8" x2="12" y2="12"/>
                    <line x1="12" y1="16" x2="12.01" y2="16"/>
                  </svg>
                  {error}
                  {error.includes('not found') && (
                    <button
                      type="button"
                      className="error-action"
                      onClick={() => { setMode(MODE_COLDSTART); setError(null) }}
                    >
                      → Try cold-start instead
                    </button>
                  )}
                </div>
              )}
            </form>
          </section>
        )}

        {/* ── Cold-start Wizard ── */}
        {mode === MODE_COLDSTART && (
          <section className="coldstart-section fade-in">
            <ColdStartWizard onComplete={handleColdStartComplete} />
          </section>
        )}

        {/* ── Loading skeletons ── */}
        {loading && (
          <section className="recs-section">
            <SkeletonGrid count={10} />
          </section>
        )}

        {/* ── Recommendations ── */}
        {!loading && recs.length > 0 && (
          <section className="recs-section fade-in">
            <div className="recs-header">
              <h2 className="recs-title">
                {source === 'hybrid' ? '🎯 Your Recommendations' : '✨ Recommended for You'}
              </h2>
              <div className="recs-meta">
                <span className="badge">
                  {source === 'hybrid' ? 'Hybrid CF + Content' : 'Content-Based'}
                </span>
                <span className="recs-count">{recs.length} results</span>
              </div>
            </div>

            <div className="anime-grid">
              {recs.map((anime, i) => (
              <AnimeCard
                  key={anime.anime_id}
                  anime={anime}
                  rank={i + 1}
                  showScore={true}
                  className={`stagger-${Math.min(i + 1, 5)}`}
                  onOpen={handleRecommendationOpen}
                />
              ))}
            </div>
          </section>
        )}

        {/* ── Default state hero stats ── */}
        {mode === MODE_NONE && recs.length === 0 && (
          <section className="stats-section fade-in stagger-2">
            <div className="stats-grid">
              <div className="stat-card glass-card">
                <div className="stat-number gradient-text">41K+</div>
                <div className="stat-label">Users</div>
              </div>
              <div className="stat-card glass-card">
                <div className="stat-number gradient-text">6M+</div>
                <div className="stat-label">Ratings</div>
              </div>
              <div className="stat-card glass-card">
                <div className="stat-number gradient-text">5,160</div>
                <div className="stat-label">Anime</div>
              </div>
              <div className="stat-card glass-card">
                <div className="stat-number gradient-text">F1=0.10</div>
                <div className="stat-label">Offline Score</div>
              </div>
            </div>

            <div className="how-it-works">
              <h2 className="section-title">How It Works</h2>
              <div className="steps-grid">
                <div className="step-card glass-card">
                  <div className="step-num">1</div>
                  <h3>Collaborative Filtering</h3>
                  <p>SVD matrix factorization finds users with similar taste</p>
                </div>
                <div className="step-card glass-card">
                  <div className="step-num">2</div>
                  <h3>Content Similarity</h3>
                  <p>TF-IDF + LSA on synopses + genre Jaccard similarity</p>
                </div>
                <div className="step-card glass-card">
                  <div className="step-num">3</div>
                  <h3>Hybrid Scoring</h3>
                  <p>65% content + 35% CF, tuned to F1=0.1044 on 1.2M test ratings</p>
                </div>
              </div>
            </div>
          </section>
        )}

      </div>
    </div>
  )
}
