/**
 * Generate a deterministic gradient background from an anime ID.
 * Each anime gets a unique, beautiful color pair.
 */
export function posterGradient(animeId) {
  const palettes = [
    ['#7c3aed', '#ec4899'],
    ['#2563eb', '#7c3aed'],
    ['#059669', '#2563eb'],
    ['#d97706', '#ec4899'],
    ['#dc2626', '#7c3aed'],
    ['#0891b2', '#059669'],
    ['#7c3aed', '#0891b2'],
    ['#9333ea', '#f59e0b'],
    ['#be185d', '#7c3aed'],
    ['#1d4ed8', '#0f766e'],
    ['#c2410c', '#7c3aed'],
    ['#4f46e5', '#06b6d4'],
  ]
  const idx = Math.abs(animeId) % palettes.length
  const [a, b] = palettes[idx]
  const angle = (animeId * 37) % 360
  return `linear-gradient(${angle}deg, ${a}, ${b})`
}

/**
 * Format a large number with K/M suffix.
 */
export function formatNumber(n) {
  if (!n && n !== 0) return '—'
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + 'M'
  if (n >= 1_000)     return (n / 1_000).toFixed(0) + 'K'
  return String(n)
}

/**
 * Parse genre string (comma-separated) into an array.
 */
export function parseGenres(genreStr) {
  if (!genreStr) return []
  return genreStr.split(',').map(g => g.trim()).filter(Boolean)
}

/**
 * Get star string from a 0-10 rating.
 */
export function starsFromRating(rating) {
  if (!rating) return '—'
  const stars = Math.round(rating / 2)
  return '★'.repeat(stars) + '☆'.repeat(5 - stars)
}
