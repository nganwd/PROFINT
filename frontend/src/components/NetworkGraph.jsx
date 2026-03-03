import { useEffect, useRef } from 'react'
import * as d3 from 'd3'

const NODE_COLORS = {
    target: '#f59e0b',
    platform: '#3b82f6',
    organization: '#22c55e',
    person: '#6b7280',
    skill: '#8b5cf6',
}

const NODE_SIZES = {
    target: 24,
    platform: 16,
    organization: 18,
    person: 14,
    skill: 12,
}

const NODE_ICONS = {
    target: '👤',
    platform: '🔗',
    organization: '🏢',
    person: '👥',
    skill: '⚡',
}

export default function NetworkGraph({ graphData }) {
    const svgRef = useRef(null)
    const tooltipRef = useRef(null)

    useEffect(() => {
        if (!graphData || !graphData.nodes || graphData.nodes.length === 0) return

        const svg = d3.select(svgRef.current)
        svg.selectAll('*').remove()

        const container = svgRef.current.parentElement
        const width = container.clientWidth
        const height = container.clientHeight || 600

        svg.attr('viewBox', [0, 0, width, height])

        // Create copies of nodes and edges
        const nodes = graphData.nodes.map(n => ({ ...n }))
        const links = graphData.edges.map(e => ({
            source: e.source,
            target: e.target,
            type: e.type || '',
            label: e.label || '',
        }))

        // Simulation
        const simulation = d3.forceSimulation(nodes)
            .force('link', d3.forceLink(links).id(d => d.id).distance(120))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(width / 2, height / 2))
            .force('collision', d3.forceCollide().radius(d => (NODE_SIZES[d.type] || 14) + 10))

        // Zoom
        const g = svg.append('g')
        svg.call(d3.zoom()
            .scaleExtent([0.3, 3])
            .on('zoom', (event) => g.attr('transform', event.transform))
        )

        // Links
        const link = g.append('g')
            .selectAll('line')
            .data(links)
            .join('line')
            .attr('stroke', 'rgba(255,255,255,0.1)')
            .attr('stroke-width', 1.5)

        // Link labels
        const linkLabel = g.append('g')
            .selectAll('text')
            .data(links)
            .join('text')
            .text(d => d.label)
            .attr('font-size', 9)
            .attr('fill', 'rgba(255,255,255,0.25)')
            .attr('text-anchor', 'middle')

        // Nodes
        const node = g.append('g')
            .selectAll('g')
            .data(nodes)
            .join('g')
            .attr('cursor', 'pointer')
            .call(d3.drag()
                .on('start', (event, d) => {
                    if (!event.active) simulation.alphaTarget(0.3).restart()
                    d.fx = d.x; d.fy = d.y
                })
                .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y })
                .on('end', (event, d) => {
                    if (!event.active) simulation.alphaTarget(0)
                    d.fx = null; d.fy = null
                })
            )

        // Node circles
        node.append('circle')
            .attr('r', d => NODE_SIZES[d.type] || 14)
            .attr('fill', d => NODE_COLORS[d.type] || '#6b7280')
            .attr('stroke', d => d.type === 'target' ? '#fbbf24' : 'rgba(255,255,255,0.1)')
            .attr('stroke-width', d => d.type === 'target' ? 3 : 1)
            .attr('opacity', 0.85)

        // Node labels
        node.append('text')
            .text(d => d.label || d.id)
            .attr('dy', d => (NODE_SIZES[d.type] || 14) + 14)
            .attr('text-anchor', 'middle')
            .attr('font-size', 11)
            .attr('font-weight', d => d.type === 'target' ? 700 : 400)
            .attr('fill', d => d.type === 'target' ? '#fbbf24' : 'rgba(255,255,255,0.6)')

        // Node icons
        node.append('text')
            .text(d => NODE_ICONS[d.type] || '•')
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'central')
            .attr('font-size', d => (NODE_SIZES[d.type] || 14) * 0.8)

        // Hover effects
        node.on('mouseover', function (event, d) {
            d3.select(this).select('circle')
                .transition().duration(200)
                .attr('r', (NODE_SIZES[d.type] || 14) * 1.3)
                .attr('opacity', 1)

            // Highlight connected
            link.attr('stroke', l =>
                (l.source.id === d.id || l.target.id === d.id) ? NODE_COLORS[d.type] || '#fff' : 'rgba(255,255,255,0.05)')
                .attr('stroke-width', l =>
                    (l.source.id === d.id || l.target.id === d.id) ? 2.5 : 1)
        })
            .on('mouseout', function (event, d) {
                d3.select(this).select('circle')
                    .transition().duration(200)
                    .attr('r', NODE_SIZES[d.type] || 14)
                    .attr('opacity', 0.85)

                link.attr('stroke', 'rgba(255,255,255,0.1)').attr('stroke-width', 1.5)
            })

        // Simulation tick
        simulation.on('tick', () => {
            link
                .attr('x1', d => d.source.x)
                .attr('y1', d => d.source.y)
                .attr('x2', d => d.target.x)
                .attr('y2', d => d.target.y)

            linkLabel
                .attr('x', d => (d.source.x + d.target.x) / 2)
                .attr('y', d => (d.source.y + d.target.y) / 2)

            node.attr('transform', d => `translate(${d.x},${d.y})`)
        })

        return () => simulation.stop()
    }, [graphData])

    if (!graphData || !graphData.nodes || graphData.nodes.length === 0) {
        return (
            <div className="empty-state">
                <div className="empty-state-icon">🕸️</div>
                <div className="empty-state-title">No Network Data</div>
                <div className="empty-state-desc">Complete a search to see the relationship network</div>
            </div>
        )
    }

    return (
        <div style={{ position: 'relative' }}>
            <div className="graph-container">
                <svg ref={svgRef} />
            </div>

            {/* Legend */}
            <div className="graph-legend">
                {Object.entries(NODE_COLORS).map(([type, color]) => (
                    <div key={type} className="legend-item">
                        <div className="legend-dot" style={{ background: color }} />
                        <span style={{ textTransform: 'capitalize' }}>{type}</span>
                    </div>
                ))}
            </div>

            <div ref={tooltipRef} />
        </div>
    )
}
