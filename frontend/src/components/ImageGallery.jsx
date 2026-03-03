import { useState, useRef } from 'react'

export default function ImageGallery({ jobId, images, documents, onUpload }) {
    const [lightbox, setLightbox] = useState(null)
    const fileInputRef = useRef(null)

    const allImages = images || []
    const allDocs = documents || []

    const handleUpload = async (e) => {
        const file = e.target.files[0]
        if (!file || !jobId) return

        const formData = new FormData()
        formData.append('file', file)

        const isImage = file.type.startsWith('image/')
        formData.append('file_type', isImage ? 'image' : 'document')

        try {
            const resp = await fetch(`/api/search/${jobId}/upload`, {
                method: 'POST',
                body: formData,
            })
            if (resp.ok && onUpload) {
                onUpload(await resp.json())
            }
        } catch (err) {
            console.error('Upload failed:', err)
        }

        e.target.value = ''
    }

    if (allImages.length === 0 && allDocs.length === 0 && !jobId) {
        return (
            <div className="empty-state">
                <div className="empty-state-icon">🖼️</div>
                <div className="empty-state-title">No Images or Documents</div>
                <div className="empty-state-desc">Complete a search to see scraped images and documents</div>
            </div>
        )
    }

    return (
        <div>
            {/* Images Section */}
            <div className="card" style={{ marginBottom: 16 }}>
                <div className="card-header">
                    <div>
                        <div className="card-title">🖼️ Images ({allImages.length})</div>
                        <div className="card-subtitle">Profile photos and scraped images</div>
                    </div>
                    <button className="btn btn-secondary btn-sm"
                        onClick={() => fileInputRef.current?.click()}>
                        📤 Upload
                    </button>
                    <input ref={fileInputRef} type="file" accept="image/*,.pdf,.doc,.docx"
                        style={{ display: 'none' }} onChange={handleUpload} />
                </div>

                <div className="gallery-grid">
                    {allImages.map((img, idx) => {
                        const src = typeof img === 'string' ? img : img.url || ''
                        const platform = typeof img === 'object' ? img.platform || '' : ''
                        // Determine if it's a local file or URL
                        const imgSrc = src.startsWith('http') ? src :
                            jobId ? `/api/search/${jobId}/files/images/${src.split(/[/\\]/).pop()}` : src

                        return (
                            <div key={idx} className="gallery-item" onClick={() => setLightbox(imgSrc)}>
                                <img src={imgSrc} alt={`Image ${idx + 1}`}
                                    onError={(e) => { e.target.style.display = 'none' }} />
                                {platform && <div className="gallery-item-badge">{platform}</div>}
                            </div>
                        )
                    })}

                    {/* Upload button tile */}
                    <div className="gallery-upload-btn" onClick={() => fileInputRef.current?.click()}>
                        <span style={{ fontSize: 24 }}>+</span>
                        <span>Upload Image</span>
                    </div>
                </div>
            </div>

            {/* Documents Section */}
            {allDocs.length > 0 && (
                <div className="card">
                    <div className="card-header">
                        <div>
                            <div className="card-title">📄 Documents ({allDocs.length})</div>
                            <div className="card-subtitle">Scraped PDFs, resumes, and other documents</div>
                        </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {allDocs.map((doc, idx) => {
                            const src = typeof doc === 'string' ? doc : doc.url || ''
                            const filename = src.split(/[/\\]/).pop() || `Document ${idx + 1}`
                            const docUrl = src.startsWith('http') ? src :
                                jobId ? `/api/search/${jobId}/files/documents/${filename}` : src

                            return (
                                <a key={idx} href={docUrl} target="_blank" rel="noopener noreferrer"
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: 10,
                                        padding: '10px 14px',
                                        background: 'var(--bg-input)',
                                        borderRadius: 'var(--radius-md)',
                                        border: '1px solid var(--border-subtle)',
                                        color: 'var(--text-primary)',
                                        textDecoration: 'none',
                                        fontSize: 13,
                                        transition: 'border-color 0.2s',
                                    }}
                                    onMouseOver={e => e.currentTarget.style.borderColor = 'var(--accent)'}
                                    onMouseOut={e => e.currentTarget.style.borderColor = 'var(--border-subtle)'}
                                >
                                    <span>📄</span>
                                    <span style={{ flex: 1 }}>{filename}</span>
                                    <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>↗ Open</span>
                                </a>
                            )
                        })}
                    </div>
                </div>
            )}

            {/* Lightbox */}
            {lightbox && (
                <div className="lightbox-overlay" onClick={() => setLightbox(null)}>
                    <img src={lightbox} alt="Full size" onClick={e => e.stopPropagation()} />
                    <button className="lightbox-close" onClick={() => setLightbox(null)}>✕</button>
                </div>
            )}
        </div>
    )
}
