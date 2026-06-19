import { Link } from 'react-router-dom'
import { posterGradient, parseGenres, formatNumber } from '../utils/helpers'
import './AnimeCard.css'

/**
 * Anime card — used in recommendation grid and search results.
 * Props:
 *   anime: { anime_id | id, name, genre, score?, rating, members, type, episodes }
 *   rank: optional rank number (1, 2, 3…)
 *   showScore: show recommendation score pill
 */
export default function AnimeCard({ anime, rank, showScore = false, onOpen }) {
  const id     = anime.anime_id ?? anime.id
  const genres = parseGenres(anime.genre).slice(0, 3)
  const bg     = posterGradient(id)
  const rating = typeof anime.rating === 'number' ? anime.rating.toFixed(1) : '—'

  return (
    <Link
      to={`/anime/${id}`}
      className="anime-card fade-in"
      id={`card-${id}`}
      onClick={() => onOpen?.(anime)}
    >
      {/* Poster area */}
      <div className="card-poster" style={{ background: bg }}>
        {rank && <span className="card-rank">#{rank}</span>}
        <span className="card-type-badge">{anime.type || 'TV'}</span>
        <div className="card-poster-title">{anime.name}</div>
      </div>

      {/* Body */}
      <div className="card-body">
        <h3 className="card-name">{anime.name}</h3>

        {/* Genres */}
        {genres.length > 0 && (
          <div className="tag-row card-genres">
            {genres.map(g => (
              <span key={g} className="badge">{g}</span>
            ))}
          </div>
        )}

        {/* Stats row */}
        <div className="card-stats">
          <span className="stat">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
            </svg>
            {rating}
          </span>
          <span className="stat">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>
              <path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>
            </svg>
            {formatNumber(anime.members)}
          </span>
        </div>

        {/* Recommendation score */}
        {showScore && typeof anime.score === 'number' && (
          <div className="card-score-row">
            <span className="score-pill">
              <svg width="10" height="10" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
              </svg>
              {(anime.score * 100).toFixed(0)}% match
            </span>
          </div>
        )}

        {anime.explanation && (
          <p className="card-explanation">{anime.explanation}</p>
        )}
      </div>
    </Link>
  )
}
