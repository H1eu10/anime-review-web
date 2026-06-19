import { Component } from 'react'
import './ErrorBoundary.css'

/**
 * Error boundary for graceful error handling.
 * Catches any errors in child components and displays fallback UI.
 */
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('Error caught by boundary:', error, errorInfo)
  }

  resetError = () => {
    this.setState({ hasError: false, error: null })
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="page">
          <div className="container">
            <div className="empty-state" style={{ marginTop: '4rem' }}>
              <span className="icon" style={{ fontSize: '4rem' }}>😢</span>
              <h2 style={{ marginTop: '1.5rem' }}>Oops, something went wrong</h2>
              <p style={{ color: '#666', marginBottom: '2rem' }}>
                {this.state.error?.message || 'An unexpected error occurred'}
              </p>
              <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
                <button className="btn btn-primary" onClick={this.resetError}>
                  Try Again
                </button>
                <button className="btn btn-ghost" onClick={() => window.location.href = '/'}>
                  Go Home
                </button>
              </div>
            </div>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
