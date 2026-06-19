import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
})

// ── Recommendations ────────────────────────────────────────────────────────

/**
 * Get hybrid recommendations for a known user.
 * @param {number} userId
 * @param {number} k
 * @returns {Promise<{user_id, recommendations, source}>}
 */
export async function getRecommendations(userId, k = 10) {
  const { data } = await api.post('/recommend', { user_id: userId }, { params: { k } })
  return data
}

/**
 * Get content-based recommendations for a new user (cold-start).
 * @param {number[]} animeIds - list of 5-10 anime IDs the user likes
 * @param {number[]} [ratings] - optional ratings for those anime
 * @param {number} k
 */
export async function getColdStartRecommendations(animeIds, ratings = null, k = 10) {
  const payload = { anime_ids: animeIds }
  if (ratings) payload.ratings = ratings
  const { data } = await api.post('/recommend/cold-start', payload, { params: { k } })
  return data
}

// ── Anime info ─────────────────────────────────────────────────────────────

/**
 * Get detailed metadata for one anime.
 * @param {number} animeId
 */
export async function getAnimeInfo(animeId) {
  const { data } = await api.get(`/anime/${animeId}`)
  return data
}

/**
 * Search / browse anime with optional filters.
 * @param {{ q?, genre?, type?, page?, page_size? }} params
 */
export async function searchAnime(params = {}) {
  const { data } = await api.get('/anime', { params })
  return data
}

// Feedback and online metrics

export async function submitFeedback({ userId, animeId, action, rating = null, requestId = null }) {
  const payload = {
    anime_id: animeId,
    action,
  }
  if (userId !== null && userId !== undefined) payload.user_id = Number(userId)
  if (rating !== null && rating !== undefined) payload.rating = Number(rating)
  if (requestId) payload.request_id = requestId

  const { data } = await api.post('/feedback', payload)
  return data
}

export async function getAnalytics(days = 7) {
  const { data } = await api.get('/analytics/stats', { params: { days } })
  return data
}

export async function getMetricsComparison() {
  const { data } = await api.get('/analytics/metrics-comparison')
  return data
}

export async function triggerRetraining() {
  const { data } = await api.post('/admin/retrain')
  return data
}

// ── Health ─────────────────────────────────────────────────────────────────

export async function getHealth() {
  const { data } = await api.get('/health')
  return data
}

export default api
