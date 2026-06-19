import './LoadingSpinner.css'

export function LoadingSpinner({ label = 'Loading…' }) {
  return (
    <div className="spinner-wrap">
      <div className="spinner" />
      {label && <p className="spinner-label">{label}</p>}
    </div>
  )
}

/** Full-page skeleton grid for recommendation lists */
export function SkeletonGrid({ count = 10 }) {
  return (
    <div className="anime-grid">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="skeleton-card" />
      ))}
    </div>
  )
}
