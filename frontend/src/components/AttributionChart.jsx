import { useRef, useEffect } from 'react'
import { Chart, ArcElement, Tooltip, Legend } from 'chart.js'
import { Doughnut } from 'react-chartjs-2'

Chart.register(ArcElement, Tooltip, Legend)

const PLATFORM_COLORS = {
    linkedin: '#0a66c2',
    github: '#8b5cf6',
    google: '#ea4335',
    facebook: '#1877f2',
    instagram: '#e1306c',
    twitter: '#1da1f2',
    username_enum: '#6b7280',
}

export default function AttributionChart({ attribution }) {
    if (!attribution || Object.keys(attribution).length === 0) {
        return (
            <div className="empty-state">
                <div className="empty-state-icon">📊</div>
                <div className="empty-state-title">No Attribution Data</div>
                <div className="empty-state-desc">Complete a search to see platform attribution</div>
            </div>
        )
    }

    // Filter out platforms with 0%
    const entries = Object.entries(attribution)
        .filter(([, pct]) => pct > 0)
        .sort((a, b) => b[1] - a[1])

    const labels = entries.map(([platform]) => platform.charAt(0).toUpperCase() + platform.slice(1).replace('_', ' '))
    const values = entries.map(([, pct]) => pct)
    const colors = entries.map(([platform]) => PLATFORM_COLORS[platform] || '#6b7280')

    const chartData = {
        labels,
        datasets: [{
            data: values,
            backgroundColor: colors.map(c => c + 'dd'),
            borderColor: colors,
            borderWidth: 2,
            hoverBorderWidth: 3,
            hoverOffset: 8,
        }],
    }

    const chartOptions = {
        responsive: true,
        maintainAspectRatio: true,
        cutout: '65%',
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: 'rgba(22, 22, 31, 0.95)',
                titleColor: '#e8e8f0',
                bodyColor: '#9090a8',
                borderColor: '#2a2a3a',
                borderWidth: 1,
                padding: 12,
                cornerRadius: 8,
                callbacks: {
                    label: (ctx) => `${ctx.label}: ${ctx.raw}%`,
                },
            },
        },
    }

    return (
        <div style={{ maxWidth: 700, margin: '0 auto' }}>
            <div className="card">
                <div className="card-header">
                    <div>
                        <div className="card-title">📊 Platform Attribution</div>
                        <div className="card-subtitle">Percentage of profile data from each source</div>
                    </div>
                </div>

                <div className="attribution-container">
                    <div style={{ width: 250, height: 250 }}>
                        <Doughnut data={chartData} options={chartOptions} />
                    </div>

                    <div className="attribution-legend">
                        {entries.map(([platform, pct], idx) => (
                            <div key={platform} className="attribution-item">
                                <div className="attribution-color"
                                    style={{ background: PLATFORM_COLORS[platform] || '#6b7280' }} />
                                <span className="attribution-label">
                                    {platform.replace('_', ' ')}
                                </span>
                                <span className="attribution-pct">{pct}%</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    )
}
