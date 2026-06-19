import { useState, useEffect } from 'react'
import { searchAnime, getColdStartRecommendations } from '../api/client'
import { posterGradient, parseGenres } from '../utils/helpers'
import './ColdStartWizard.css'

const STEP_PICK   = 'pick'
const STEP_RESULT = 'result'

/**
 * Multi-step wizard for cold-start users.
 * Step 1: Search & pick 5-10 anime
 * Step 2: Submit → get content-based recommendations
 *
 * Props:
 *   onComplete(recommendations) — called with recs array when done
 */
export default function ColdStartWizard({ onComplete }) {
  const [step,       setStep]       = useState(STEP_PICK)
  const [query,      setQuery]      = useState('')
  const [results,    setResults]    = useState([])
  const [selected,   setSelected]   = useState([])  // {id, name, genre}
  const [searching,  setSearching]  = useState(false)
  const [loading,    setLoading]    = useState(false)
  const [error,      setError]      = useState(null)

  // Debounced search
  useEffect(() => {
    if (query.trim().length < 2) { setResults([]); return }
    const timer = setTimeout(async () => {
      setSearching(true)
      try {
        const data = await searchAnime({ q: query, page_size: 12 })
        setResults(data.results)
      } catch {
        setResults([])
      } finally {
        setSearching(false)
      }
    }, 350)
    return () => clearTimeout(timer)
  }, [query])

  function toggleSelect(anime) {
    setSelected(prev => {
      const exists = prev.find(a => a.id === anime.id)
      if (exists) return prev.filter(a => a.id !== anime.id)
      if (prev.length >= 10) return prev   // cap at 10
      return [...prev, anime]
    })
  }

  async function handleSubmit() {
    if (selected.length < 1) return
    setLoading(true)
    setError(null)
    try {
      const data = await getColdStartRecommendations(selected.map(a => a.id))
      onComplete(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to get recommendations. Try different anime.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="wizard">
      {/* Header */}
      <div className="wizard-header">
        <h2 className="wizard-title">
          <span className="gradient-text">New here?</span> Tell us what you like
        </h2>
        <p className="wizard-subtitle">
          Pick 5–10 anime you enjoy and we'll find your perfect matches
        </p>

        {/* Progress */}
        <div className="wizard-progress">
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${Math.min(100, (selected.length / 5) * 100)}%` }}
            />
          </div>
          <span className="progress-label">
            {selected.length}/5 minimum selected
          </span>
        </div>
      </div>

      {/* Selected chips */}
      {selected.length > 0 && (
        <div className="wizard-chips">
          {selected.map(a => (
            <button
              key={a.id}
              className="chip"
              onClick={() => toggleSelect(a)}
              title="Click to remove"
            >
              <span
                className="chip-dot"
                style={{ background: posterGradient(a.id) }}
              />
              {a.name}
              <span className="chip-remove">✕</span>
            </button>
          ))}
        </div>
      )}

      {/* Search */}
      <div className="wizard-search">
        <div className="wizard-search-input-wrap">
          <svg className="search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
          </svg>
          <input
            id="wizard-search-input"
            type="text"
            placeholder="Search for anime (e.g. Naruto, Attack on Titan…)"
            value={query}
            onChange={e => setQuery(e.target.value)}
            autoFocus
          />
          {searching && <div className="mini-spinner" />}
        </div>
      </div>

      {/* Results grid */}
      {results.length > 0 && (
        <div className="wizard-results">
          {results.map(anime => {
            const isSelected = !!selected.find(a => a.id === anime.id)
            const genres = parseGenres(anime.genre).slice(0, 2)
            return (
              <button
                key={anime.id}
                id={`wizard-anime-${anime.id}`}
                className={`wizard-result-item ${isSelected ? 'selected' : ''}`}
                onClick={() => toggleSelect(anime)}
              >
                <div className="result-poster" style={{ background: posterGradient(anime.id) }}>
                  {isSelected && <span className="result-check">✓</span>}
                </div>
                <div className="result-info">
                  <span className="result-name">{anime.name}</span>
                  <div className="tag-row">
                    {genres.map(g => <span key={g} className="badge">{g}</span>)}
                  </div>
                </div>
              </button>
            )
          })}
        </div>
      )}

      {/* Empty search hint */}
      {query.length < 2 && results.length === 0 && (
        <div className="wizard-hint">
          <span className="hint-icon">🔍</span>
          <p>Start typing an anime name above to search</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="wizard-error">{error}</div>
      )}

      {/* Submit */}
      <div className="wizard-footer">
        <button
          id="wizard-submit-btn"
          className="btn btn-primary"
          onClick={handleSubmit}
          disabled={selected.length < 1 || loading}
          style={{ padding: '0.75rem 2rem', fontSize: '1rem' }}
        >
          {loading ? (
            <>
              <div className="mini-spinner" />
              Finding recommendations…
            </>
          ) : (
            <>
              ✨ Get My Recommendations
              {selected.length > 0 && ` (${selected.length} selected)`}
            </>
          )}
        </button>
      </div>
    </div>
  )
}
