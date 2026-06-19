import { useState, useEffect, useCallback } from 'react'
import { searchAnime } from '../api/client'
import './GenreFilter.css'

const GENRES = [
  'Action', 'Adventure', 'Comedy', 'Drama', 'Fantasy',
  'Horror', 'Mecha', 'Music', 'Mystery', 'Psychological',
  'Romance', 'Sci-Fi', 'Slice of Life', 'Sports', 'Supernatural', 'Thriller',
]

const TYPES = ['TV', 'Movie', 'OVA', 'ONA', 'Special']

/**
 * Genre + type filter bar.
 * Props:
 *   onFilter(genre, type) — called when user picks a filter
 *   activeGenre, activeType — controlled state from parent
 */
export default function GenreFilter({ onFilter, activeGenre = '', activeType = '' }) {
  return (
    <div className="filter-bar">
      {/* Genre tags */}
      <div className="filter-section">
        <span className="filter-label">Genre</span>
        <div className="filter-tags">
          <button
            id="genre-all"
            className={`filter-tag ${activeGenre === '' ? 'active' : ''}`}
            onClick={() => onFilter('', activeType)}
          >All</button>
          {GENRES.map(g => (
            <button
              key={g}
              id={`genre-${g.toLowerCase().replace(/\s+/g, '-')}`}
              className={`filter-tag ${activeGenre === g ? 'active' : ''}`}
              onClick={() => onFilter(g === activeGenre ? '' : g, activeType)}
            >{g}</button>
          ))}
        </div>
      </div>

      {/* Type tags */}
      <div className="filter-section">
        <span className="filter-label">Type</span>
        <div className="filter-tags">
          <button
            id="type-all"
            className={`filter-tag ${activeType === '' ? 'active' : ''}`}
            onClick={() => onFilter(activeGenre, '')}
          >All</button>
          {TYPES.map(t => (
            <button
              key={t}
              id={`type-${t.toLowerCase()}`}
              className={`filter-tag ${activeType === t ? 'active' : ''}`}
              onClick={() => onFilter(activeGenre, t === activeType ? '' : t)}
            >{t}</button>
          ))}
        </div>
      </div>
    </div>
  )
}
