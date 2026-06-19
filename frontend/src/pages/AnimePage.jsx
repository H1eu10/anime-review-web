import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { getAnimeInfo, submitFeedback } from '../api/client'
import { posterGradient, parseGenres, formatNumber, starsFromRating } from '../utils/helpers'
import { LoadingSpinner } from '../components/LoadingSpinner'
import './AnimePage.css'

export default function AnimePage() {
  const { id }     = useParams()
  const navigate   = useNavigate()
  const [anime,    setAnime]   = useState(null)
  const [loading,  setLoading] = useState(true)
  const [error,    setError]   = useState(null)
  const [ratingValue, setRatingValue] = useState('')
  const [ratingStatus, setRatingStatus] = useState(null)
  const [ratingLoading, setRatingLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    setError(null)
    getAnimeInfo(Number(id))
      .then(data => setAnime(data))
      .catch(err => setError(err.response?.data?.detail || 'Anime not found'))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return (
    <div className="page">
      <div className="container">
        <LoadingSpinner label="Loading anime details…" />
      </div>
    </div>
  )

  if (error) return (
    <div className="page">
      <div className="container">
        <div className="empty-state">
          <span className="icon">😢</span>
          <h2>{error}</h2>
          <button className="btn btn-ghost" onClick={() => navigate(-1)}>← Go back</button>
        </div>
      </div>
    </div>
  )

  if (!anime) return null

  async function handleSubmitRating(e) {
    e.preventDefault()
    const value = Number(ratingValue)
    if (!value || value < 1 || value > 10) {
      setRatingStatus({ type: 'error', text: 'Choose a rating from 1 to 10.' })
      return
    }

    const storedUserId = localStorage.getItem('animeRecUserId')
    const storedRequestId = localStorage.getItem('animeRecRequestId')
    setRatingLoading(true)
    setRatingStatus(null)
    try {
      await submitFeedback({
        userId: storedUserId ? Number(storedUserId) : 0,
        animeId: anime.id,
        action: 'rate',
        rating: value,
        requestId: storedRequestId,
      })
      setRatingStatus({ type: 'success', text: 'Rating saved for the next retraining run.' })
    } catch (err) {
      setRatingStatus({
        type: 'error',
        text: err.response?.data?.detail || 'Could not save rating.',
      })
    } finally {
      setRatingLoading(false)
    }
  }

  const genres   = parseGenres(anime.genre)
  const bg       = posterGradient(anime.id)
  const episodes = anime.episodes > 0 ? anime.episodes : '?'
  const stars    = starsFromRating(anime.rating)

  return (
    <div className="page">
      <div className="container">

        {/* Breadcrumb */}
        <nav className="breadcrumb fade-in">
          <Link to="/" className="breadcrumb-link">Home</Link>
          <span className="breadcrumb-sep">›</span>
          <Link to="/search" className="breadcrumb-link">Browse</Link>
          <span className="breadcrumb-sep">›</span>
          <span className="breadcrumb-current">{anime.name}</span>
        </nav>

        {/* Hero banner */}
        <div className="anime-hero fade-in" style={{ '--poster-bg': bg }}>
          <div className="anime-hero-bg" style={{ background: bg }} />
          <div className="anime-hero-content">
            {/* Large poster placeholder */}
            <div className="anime-poster-large" style={{ background: bg }}>
              <span className="poster-id">#{anime.id}</span>
            </div>

            {/* Info */}
            <div className="anime-info">
              <div className="anime-type-row">
                <span className="badge" style={{ fontSize: '0.8rem' }}>{anime.type}</span>
                <span className="anime-episodes">{episodes} ep{episodes !== 1 ? 's' : ''}</span>
              </div>
              <h1 className="anime-name">{anime.name}</h1>

              {/* Stars + rating */}
              <div className="anime-rating-row">
                <span className="stars">{stars}</span>
                <span className="rating-number">{anime.rating > 0 ? anime.rating.toFixed(2) : '—'} / 10</span>
              </div>

              {/* Genres */}
              {genres.length > 0 && (
                <div className="tag-row">
                  {genres.map(g => (
                    <Link
                      key={g}
                      to={`/search?genre=${encodeURIComponent(g)}`}
                      className="badge genre-link"
                      id={`genre-tag-${g.toLowerCase().replace(/\s+/g, '-')}`}
                    >
                      {g}
                    </Link>
                  ))}
                </div>
              )}

              {/* Members */}
              <div className="anime-members">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
                  <circle cx="9" cy="7" r="4"/>
                  <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
                  <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
                </svg>
                <span>{formatNumber(anime.members)} members</span>
              </div>

              {/* Back button */}
              <button className="btn btn-ghost" onClick={() => navigate(-1)} style={{ marginTop: '0.5rem' }}>
                ← Back
              </button>
            </div>
          </div>
        </div>

        <section className="feedback-section fade-in">
          <h2 className="section-subtitle">Your Feedback</h2>
          <form className="rating-panel glass-card" onSubmit={handleSubmitRating}>
            <label className="rating-label" htmlFor="rating-select">
              Rate this anime
            </label>
            <select
              id="rating-select"
              value={ratingValue}
              onChange={e => setRatingValue(e.target.value)}
            >
              <option value="">Select rating</option>
              {[10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map(value => (
                <option key={value} value={value}>{value} / 10</option>
              ))}
            </select>
            <button className="btn btn-primary" type="submit" disabled={ratingLoading}>
              {ratingLoading ? 'Saving...' : 'Save Rating'}
            </button>
            {ratingStatus && (
              <span className={`rating-status ${ratingStatus.type}`}>
                {ratingStatus.text}
              </span>
            )}
          </form>
        </section>

        {/* Synopsis */}
        {anime.synopsis && (
          <section className="synopsis-section fade-in">
            <h2 className="section-subtitle">Synopsis</h2>
            <div className="synopsis-text glass-card">
              <p>{anime.synopsis}</p>
            </div>
          </section>
        )}

        {/* Details table */}
        <section className="details-section fade-in">
          <h2 className="section-subtitle">Details</h2>
          <div className="details-grid glass-card">
            <div className="detail-row">
              <span className="detail-key">ID</span>
              <span className="detail-val">#{anime.id}</span>
            </div>
            <div className="detail-row">
              <span className="detail-key">Type</span>
              <span className="detail-val">{anime.type}</span>
            </div>
            <div className="detail-row">
              <span className="detail-key">Episodes</span>
              <span className="detail-val">{episodes}</span>
            </div>
            <div className="detail-row">
              <span className="detail-key">Rating</span>
              <span className="detail-val">{anime.rating > 0 ? `${anime.rating.toFixed(2)} / 10` : 'N/A'}</span>
            </div>
            <div className="detail-row">
              <span className="detail-key">Members</span>
              <span className="detail-val">{formatNumber(anime.members)}</span>
            </div>
            <div className="detail-row">
              <span className="detail-key">Genres</span>
              <span className="detail-val">{anime.genre || '—'}</span>
            </div>
          </div>
        </section>

      </div>
    </div>
  )
}
