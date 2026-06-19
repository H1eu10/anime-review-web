import { useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import './Navbar.css'

export default function Navbar() {
  const navigate = useNavigate()
  const location = useLocation()
  const [query, setQuery] = useState('')

  function handleSearch(e) {
    e.preventDefault()
    if (query.trim()) {
      navigate(`/search?q=${encodeURIComponent(query.trim())}`)
      setQuery('')
    }
  }

  const isActive = (path) => location.pathname === path ? 'active' : ''

  return (
    <nav className="navbar">
      <div className="navbar-inner container">

        {/* Logo */}
        <Link to="/" className="navbar-logo">
          <span className="logo-icon">⛩</span>
          <span className="logo-text">Ani<span className="gradient-text">Rec</span></span>
        </Link>

        {/* Links */}
        <div className="navbar-links">
          <Link to="/" className={`nav-link ${isActive('/')}`}>Home</Link>
          <Link to="/search" className={`nav-link ${isActive('/search')}`}>Browse</Link>
          <Link to="/analytics" className={`nav-link ${isActive('/analytics')}`}>Analytics</Link>
        </div>

        {/* Search */}
        <form className="navbar-search" onSubmit={handleSearch}>
          <input
            id="navbar-search-input"
            type="text"
            placeholder="Search anime…"
            value={query}
            onChange={e => setQuery(e.target.value)}
          />
          <button type="submit" className="search-btn" aria-label="Search">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
          </button>
        </form>

      </div>
    </nav>
  )
}
