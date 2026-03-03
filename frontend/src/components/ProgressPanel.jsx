import { useEffect, useRef } from 'react'

export default function ProgressPanel({ jobId, status, progress, log, onComplete }) {
    const logEndRef = useRef(null)

    useEffect(() => {
        if (logEndRef.current) {
            logEndRef.current.scrollIntoView({ behavior: 'smooth' })
        }
    }, [log])

    const stageIcons = {
        init: '🔄',
        strategy: '🧠',
        collect: '📡',
        analyze: '🔬',
        download: '📥',
        correlate: '🔗',
        narrative: '📝',
        save: '💾',
        done: '✅',
        error: '❌',
    }

    const statusColors = {
        starting: 'var(--info)',
        running: 'var(--accent)',
        complete: 'var(--success)',
        error: 'var(--danger)',
        cancelled: 'var(--text-muted)',
    }

    return (
        <div style={{ maxWidth: 720, margin: '0 auto' }}>
            <div className="card" style={{ marginBottom: 16 }}>
                <div className="card-header">
                    <div>
                        <div className="card-title">
                            {status === 'running' && <span className="spinner" style={{ marginRight: 8 }} />}
                            {status === 'complete' ? '✅ Search Complete' :
                                status === 'error' ? '❌ Search Failed' :
                                    '🔍 Searching...'}
                        </div>
                        <div className="card-subtitle">Job ID: {jobId}</div>
                    </div>
                    <span style={{
                        padding: '4px 12px',
                        borderRadius: 'var(--radius-full)',
                        fontSize: 12,
                        fontWeight: 600,
                        background: `${statusColors[status]}22`,
                        color: statusColors[status],
                    }}>
                        {status?.toUpperCase()}
                    </span>
                </div>

                <div className="progress-bar-container" style={{ marginBottom: 12 }}>
                    <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--text-muted)' }}>
                    <span>{log.length > 0 ? log[log.length - 1].msg : 'Initializing...'}</span>
                    <span>{progress}%</span>
                </div>
            </div>

            <div className="card">
                <div className="card-header">
                    <div className="card-title">📋 Activity Log</div>
                    <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{log.length} entries</span>
                </div>

                <div className="activity-log">
                    {log.map((entry, i) => (
                        <div key={i} className="log-entry">
                            <span style={{ opacity: 0.6 }}>{stageIcons[entry.stage] || '•'}</span>
                            <span className="log-stage">[{entry.stage}]</span>
                            <span className="log-msg">{entry.msg}</span>
                        </div>
                    ))}
                    {log.length === 0 && (
                        <div style={{ color: 'var(--text-muted)', padding: 8 }}>Waiting for activity...</div>
                    )}
                    <div ref={logEndRef} />
                </div>
            </div>

            {status === 'complete' && (
                <button className="btn btn-primary btn-lg" style={{ width: '100%', marginTop: 16 }}
                    onClick={onComplete}>
                    📊 View Results
                </button>
            )}
        </div>
    )
}
