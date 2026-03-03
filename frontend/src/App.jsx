import { useState, useEffect, useRef } from 'react'
import './index.css'
import TargetForm from './components/TargetForm'
import ProgressPanel from './components/ProgressPanel'
import ProfileView from './components/ProfileView'
import NetworkGraph from './components/NetworkGraph'
import ImageGallery from './components/ImageGallery'
import AttributionChart from './components/AttributionChart'

const TABS = [
  { id: 'search', label: '🔍 Search', alwaysEnabled: true },
  { id: 'profile', label: '👤 Profile' },
  { id: 'network', label: '🕸️ Network' },
  { id: 'gallery', label: '🖼️ Gallery' },
  { id: 'attribution', label: '📊 Attribution' },
]

export default function App() {
  const [tab, setTab] = useState('search')
  const [jobId, setJobId] = useState(null)
  const [status, setStatus] = useState(null)
  const [progress, setProgress] = useState(0)
  const [log, setLog] = useState([])
  const [results, setResults] = useState(null)
  const [isRunning, setIsRunning] = useState(false)
  const eventSourceRef = useRef(null)

  // Start a new search
  const handleSearch = async (payload) => {
    try {
      setIsRunning(true)
      setStatus('starting')
      setProgress(0)
      setLog([])
      setResults(null)
      setTab('search')

      const resp = await fetch('/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!resp.ok) {
        let detail = 'Failed to start search'
        try {
          const err = await resp.json()
          detail = err.detail || detail
        } catch (_) { /* response body wasn't JSON */ }
        alert(detail)
        setIsRunning(false)
        return
      }

      const data = await resp.json()
      setJobId(data.job_id)

      // Connect to SSE stream
      connectSSE(data.job_id)
    } catch (err) {
      const msg = err.message?.includes('Failed to fetch')
        ? 'Cannot reach backend server. Make sure the backend is running on port 8000.'
        : err.message
      alert(`Error: ${msg}`)
      setIsRunning(false)
    }
  }

  const connectSSE = (id) => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
    }

    const es = new EventSource(`/api/search/${id}/stream`)
    eventSourceRef.current = es

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        setStatus(data.status)
        setProgress(data.progress || 0)

        if (data.message) {
          setLog(prev => [...prev, {
            stage: data.stage || 'info',
            msg: data.message,
            pct: data.progress || 0,
          }])
        }

        if (data.status === 'complete' || data.status === 'error') {
          es.close()
          setIsRunning(false)

          if (data.status === 'complete') {
            fetchResults(id)
          }
        }
      } catch (e) {
        console.error('SSE parse error:', e)
      }
    }

    es.onerror = () => {
      es.close()
      setIsRunning(false)
    }
  }

  const fetchResults = async (id) => {
    try {
      const resp = await fetch(`/api/search/${id}/results`)
      if (resp.ok) {
        const data = await resp.json()
        setResults(data)
      }
    } catch (err) {
      console.error('Failed to fetch results:', err)
    }
  }

  const handleViewResults = () => {
    setTab('profile')
  }

  // Cleanup SSE on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
      }
    }
  }, [])

  const hasResults = results !== null
  const profile = results?.profile
  const networkGraph = results?.network_graph
  const downloads = results?.downloads
  const attribution = profile?.platform_attribution

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="app-logo">
          <h1>PROFINT</h1>
          <span className="logo-badge">OSINT</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {jobId && (
            <span style={{ fontSize: 12, color: 'var(--text-muted)', fontFamily: 'JetBrains Mono, monospace' }}>
              Job: {jobId}
            </span>
          )}
          {isRunning && (
            <button className="btn btn-danger btn-sm" onClick={async () => {
              if (jobId) {
                await fetch(`/api/search/${jobId}`, { method: 'DELETE' })
                setIsRunning(false)
                setStatus('cancelled')
                eventSourceRef.current?.close()
              }
            }}>
              ■ Cancel
            </button>
          )}
        </div>
      </header>

      {/* Tab Navigation */}
      <nav className="tab-nav">
        {TABS.map(t => (
          <button key={t.id} className={`tab-btn ${tab === t.id ? 'active' : ''}`}
            onClick={() => setTab(t.id)}
            disabled={!t.alwaysEnabled && !hasResults}>
            {t.label}
          </button>
        ))}
      </nav>

      {/* Main Content */}
      <main className="main-content">
        {/* Search Tab */}
        {tab === 'search' && !isRunning && !hasResults && (
          <TargetForm onSubmit={handleSearch} isRunning={isRunning} />
        )}

        {/* Progress Panel (shown during search) */}
        {tab === 'search' && (isRunning || status) && (
          <ProgressPanel
            jobId={jobId}
            status={status}
            progress={progress}
            log={log}
            onComplete={handleViewResults}
          />
        )}

        {/* New Search button when results exist */}
        {tab === 'search' && hasResults && !isRunning && (
          <div style={{ maxWidth: 720, margin: '0 auto' }}>
            <ProgressPanel
              jobId={jobId}
              status={status}
              progress={progress}
              log={log}
              onComplete={handleViewResults}
            />
            <button className="btn btn-secondary btn-lg" style={{ width: '100%', marginTop: 12 }}
              onClick={() => {
                setJobId(null)
                setStatus(null)
                setProgress(0)
                setLog([])
                setResults(null)
              }}>
              🔄 New Search
            </button>
          </div>
        )}

        {/* Profile Tab */}
        {tab === 'profile' && <ProfileView profile={profile} results={results} />}

        {/* Network Tab */}
        {tab === 'network' && <NetworkGraph graphData={networkGraph} />}

        {/* Gallery Tab */}
        {tab === 'gallery' && (
          <ImageGallery
            jobId={jobId}
            images={downloads?.images || []}
            documents={downloads?.documents || []}
            onUpload={(data) => {
              // Add uploaded file to the appropriate list
              if (data.type === 'image') {
                setResults(prev => ({
                  ...prev,
                  downloads: {
                    ...prev.downloads,
                    images: [...(prev.downloads?.images || []), data.path],
                  },
                }))
              } else {
                setResults(prev => ({
                  ...prev,
                  downloads: {
                    ...prev.downloads,
                    documents: [...(prev.downloads?.documents || []), data.path],
                  },
                }))
              }
            }}
          />
        )}

        {/* Attribution Tab */}
        {tab === 'attribution' && <AttributionChart attribution={attribution} />}
      </main>
    </div>
  )
}
