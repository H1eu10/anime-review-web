import { Routes, Route } from 'react-router-dom'
import ErrorBoundary from './components/ErrorBoundary'
import Navbar from './components/Navbar'
import HomePage from './pages/HomePage'
import AnimePage from './pages/AnimePage'
import SearchPage from './pages/SearchPage'
import AnalyticsPage from './pages/AnalyticsPage'

export default function App() {
  return (
    <ErrorBoundary>
      <Navbar />
      <Routes>
        <Route path="/"           element={<HomePage />} />
        <Route path="/anime/:id"  element={<AnimePage />} />
        <Route path="/search"     element={<SearchPage />} />
        <Route path="/analytics"  element={<AnalyticsPage />} />
      </Routes>
    </ErrorBoundary>
  )
}
