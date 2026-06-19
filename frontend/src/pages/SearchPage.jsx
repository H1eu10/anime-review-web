import { useState, useEffect, useCallback } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import AnimeCard from '../components/AnimeCard'
import GenreFilter from '../components/GenreFilter'
import { SkeletonGrid } from '../components/LoadingSpinner'
import { searchAnime } from '../api/client'
import './SearchPage.css'

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  // Read initial state from URL
  const [query,    setQuery]    = useState(searchParams.get('q')     || '')
  const [genre,    setGenre]    = useState(searchParams.get('genre') || '')
  const [type,     setType]     = useState(searchParams.get('type')  || '')
  const [page,     setPage]     = useState(1)

  const [results,  setResults]  = useState([])
  const [total,    setTotal]    = useState(0)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)
  const [inputVal, setInputVal] = useState(searchParams.get('q') || '')

  const PAGE_SIZE = 20

  const doSearch = useCallback(async (q, g, t, p) => {
    setLoading(true)
    setError(null)
    try {
      const params = { page: p, page_size: PAGE_SIZE }
      if (q) params.q = q
      if (g) params.genre = g
      if (t) params.type = t
      const data = await searchAnime(params)
      setResults(data.results)
      setTotal(data.total)
    } catch (err) {
      setError(err.response?.data?.detail || 'Search failed')
    } finally {
      setLoading(false)
    }
  }, [])

  // Run search whenever query/genre/type/page changes
  useEffect(() => {
    doSearch(query, genre, type, page)
    // Sync URL
    const params = {}
    if (query) params.q = query
    if (genre) params.genre = genre
    if (type)  params.type = type
    if (page > 1) params.page = page
    setSearchParams(params, { replace: true })
  }, [query, genre, type, page])

  function handleSearchSubmit(e) {
    e.preventDefault()
    setPage(1)
    setQuery(inputVal.trim())
  }

  function handleFilter(newGenre, newType) {
    setGenre(newGenre)
    setType(newType)
    setPage(1)
  }

  const totalPages = Math.ceil(total / PAGE_SIZE)

  return (
    <div className="page">
      <div className="container">

        {/* Page header */}
        <div className="search-header fade-in">
          <h1 className="search-title">
            Browse <span className="gradient-text">Anime</span>
          </h1>
          <p className="search-subtitle">
            {total > 0
              ? `${total.toLocaleString()} anime found${query ? ` for "${query}"` : ''}`
              : 'Search or filter to explore'
            }
          </p>
        </div>

        {/* Search bar */}
        <form className="search-bar-form fade-in" onSubmit={handleSearchSubmit}>
          <div className="search-bar-wrap">
            <svg className="search-bar-icon" width="18" height="18" viewBox="0 0 24 24"
              fill="none" stroke="currentColor" strokeWidth="2.5">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
            <input
              id="search-page-input"
              type="text"
              placeholder="Search by name…"
              value={inputVal}
              onChange={e => setInputVal(e.target.value)}
            />
            {inputVal && (
              <button
                type="button"
                className="search-clear"
                onClick={() => { setInputVal(''); setQuery(''); setPage(1) }}
                aria-label="Clear"
              >✕</button>
            )}
          </div>
          <button id="search-submit-btn" type="submit" className="btn btn-primary">
            Search
          </button>
        </form>

        {/* Filters */}
        <div className="fade-in">
          <GenreFilter
            onFilter={handleFilter}
            activeGenre={genre}
            activeType={type}
          />
        </div>

        {/* Active filter chips */}
        {(genre || type || query) && (
          <div className="active-filters fade-in">
            <span className="active-filters-label">Active filters:</span>
            {query && (
              <button className="active-chip" onClick={() => { setQuery(''); setInputVal(''); setPage(1) }}>
                Search: "{query}" ✕
              </button>
            )}
            {genre && (
              <button className="active-chip" onClick={() => handleFilter('', type)}>
                Genre: {genre} ✕
              </button>
            )}
            {type && (
              <button className="active-chip" onClick={() => handleFilter(genre, '')}>
                Type: {type} ✕
              </button>
            )}
            <button
              id="clear-all-filters"
              className="btn btn-ghost"
              style={{ padding: '0.25rem 0.75rem', fontSize: '0.8rem' }}
              onClick={() => { setQuery(''); setInputVal(''); setGenre(''); setType(''); setPage(1) }}
            >
              Clear all
            </button>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="search-error fade-in">{error}</div>
        )}

        {/* Results */}
        {loading ? (
          <SkeletonGrid count={PAGE_SIZE} />
        ) : results.length > 0 ? (
          <>
            <div className="anime-grid fade-in">
              {results.map((anime, i) => (
                <AnimeCard
                  key={anime.id}
                  anime={anime}
                  className={`stagger-${Math.min((i % 5) + 1, 5)}`}
                />
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="pagination fade-in">
                <button
                  id="prev-page-btn"
                  className="btn btn-ghost"
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                >
                  ← Previous
                </button>

                <div className="page-nums">
                  {Array.from({ length: Math.min(7, totalPages) }, (_, i) => {
                    let p
                    if (totalPages <= 7) {
                      p = i + 1
                    } else if (page <= 4) {
                      p = i + 1
                    } else if (page >= totalPages - 3) {
                      p = totalPages - 6 + i
                    } else {
                      p = page - 3 + i
                    }
                    return (
                      <button
                        key={p}
                        id={`page-btn-${p}`}
                        className={`page-btn ${page === p ? 'active' : ''}`}
                        onClick={() => setPage(p)}
                      >
                        {p}
                      </button>
                    )
                  })}
                </div>

                <button
                  id="next-page-btn"
                  className="btn btn-ghost"
                  onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                  disabled={page === totalPages}
                >
                  Next →
                </button>
              </div>
            )}
          </>
        ) : !loading && (
          <div className="empty-state fade-in">
            <span className="icon">🔍</span>
            <h3>No results found</h3>
            <p>Try a different search term or remove some filters</p>
            <button
              className="btn btn-ghost"
              onClick={() => { setQuery(''); setInputVal(''); setGenre(''); setType(''); setPage(1) }}
            >
              Reset filters
            </button>
          </div>
        )}

      </div>
    </div>
  )
}
