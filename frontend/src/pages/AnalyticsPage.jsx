import { useState, useEffect } from 'react'
import { getAnalytics, getMetricsComparison, triggerRetraining } from '../api/client'
import { LoadingSpinner } from '../components/LoadingSpinner'
import './AnalyticsPage.css'

export default function AnalyticsPage() {
  const [stats, setStats] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  
  const [retrainStatus, setRetrainStatus] = useState('')
  const [isRetraining, setIsRetraining] = useState(false)

  useEffect(() => {
    async function loadData() {
      setLoading(true)
      try {
        const [statsData, metricsData] = await Promise.all([
          getAnalytics(30),
          getMetricsComparison()
        ])
        setStats(statsData)
        setMetrics(metricsData)
      } catch (err) {
        setError(err.message || 'Failed to load analytics.')
      } finally {
        setLoading(false)
      }
    }
    loadData()
  }, [])

  async function handleRetrain() {
    if (!window.confirm("Are you sure you want to trigger SVD retraining? This will consume server resources.")) return
    setIsRetraining(true)
    setRetrainStatus('Starting retraining task...')
    try {
      const result = await triggerRetraining()
      setRetrainStatus(`✅ ${result.message}`)
    } catch (err) {
      setRetrainStatus(`❌ Error: ${err.message}`)
    } finally {
      setIsRetraining(false)
    }
  }

  if (loading) return (
    <div className="page">
      <div className="container">
        <LoadingSpinner label="Loading analytics..." />
      </div>
    </div>
  )

  if (error) return (
    <div className="page">
      <div className="container">
        <div className="empty-state">
          <h2>Error loading analytics</h2>
          <p>{error}</p>
        </div>
      </div>
    </div>
  )

  return (
    <div className="page analytics-page fade-in">
      <div className="container">
        <h1 className="search-title">System <span className="gradient-text">Analytics</span></h1>
        <p className="search-subtitle" style={{ marginBottom: '2rem' }}>
          Real-time metrics, online feedback loop, and model retraining.
        </p>

        {/* Retraining Card */}
        <section className="glass-card retrain-section" style={{ marginBottom: '2rem' }}>
          <div className="retrain-header">
            <h2>Model Retraining</h2>
            <button 
              className="btn btn-primary" 
              onClick={handleRetrain} 
              disabled={isRetraining}
            >
              {isRetraining ? 'Triggering...' : '▶ Trigger SVD Retraining'}
            </button>
          </div>
          <p>
            Retraining pulls all user ratings from the feedback database and updates the Collaborative Filtering (SVD) model.
          </p>
          {retrainStatus && (
            <div className={`retrain-status ${retrainStatus.includes('Error') ? 'error' : 'success'}`}>
              {retrainStatus}
            </div>
          )}
        </section>

        <div className="analytics-grid">
          {/* Main Stats */}
          <div className="glass-card stat-card-wide">
            <h3>Online Traffic (Last {stats.period_days} Days)</h3>
            <div className="stats-row">
              <div className="stat-item">
                <span className="stat-val">{stats.total_requests}</span>
                <span className="stat-lbl">Total Requests</span>
              </div>
              <div className="stat-item">
                <span className="stat-val">{stats.unique_users}</span>
                <span className="stat-lbl">Unique Users</span>
              </div>
              <div className="stat-item">
                <span className="stat-val">{(stats.ctr * 100).toFixed(1)}%</span>
                <span className="stat-lbl">Overall CTR</span>
              </div>
            </div>
          </div>

          {/* Interactions Breakdown */}
          <div className="glass-card">
            <h3>User Interactions</h3>
            <ul className="metrics-list">
              <li>
                <span>Clicks</span>
                <span>{stats.interactions.click || 0}</span>
              </li>
              <li>
                <span>Ratings Given</span>
                <span>{stats.interactions.rate || 0}</span>
              </li>
              <li>
                <span>Avg Clicks / Req</span>
                <span>{stats.avg_clicks_per_request.toFixed(2)}</span>
              </li>
            </ul>
          </div>

          {/* User Types */}
          <div className="glass-card">
            <h3>Traffic Source</h3>
            <ul className="metrics-list">
              <li>
                <span>Known Users (CF)</span>
                <span>{stats.by_type.known || 0}</span>
              </li>
              <li>
                <span>New Users (Cold-Start)</span>
                <span>{stats.by_type.new || 0}</span>
              </li>
            </ul>
          </div>
        </div>

        <h2 className="section-title" style={{ marginTop: '3rem' }}>Offline vs Online Comparison</h2>
        
        <div className="metrics-comparison-grid">
          <div className="glass-card metrics-offline">
            <h3>Offline Metrics (КНИР 1)</h3>
            <ul className="metrics-list">
              <li>
                <span>Precision@10 (F1)</span>
                <span className="stat-val-sm">{metrics.offline_metrics.f1?.toFixed(4)}</span>
              </li>
              <li>
                <span>Recall@10</span>
                <span className="stat-val-sm">{metrics.offline_metrics['recall@10']?.toFixed(4)}</span>
              </li>
              <li>
                <span>NDCG</span>
                <span className="stat-val-sm">{metrics.offline_metrics['ndcg@10']?.toFixed(4)}</span>
              </li>
            </ul>
          </div>
          
          <div className="glass-card metrics-online">
            <h3>Online Metrics (Giai đoạn 3)</h3>
            <ul className="metrics-list">
              <li>
                <span>Click-Through Rate (CTR)</span>
                <span className="stat-val-sm highlight-val">
                  {((metrics.online_metrics.ctr_30d || 0) * 100).toFixed(2)}%
                </span>
              </li>
            </ul>
            <p className="interpretation-text">
              {metrics.interpretation.summary}
            </p>
          </div>
        </div>

      </div>
    </div>
  )
}
