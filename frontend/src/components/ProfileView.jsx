export default function ProfileView({ profile, results }) {
    if (!profile) {
        return (
            <div className="empty-state">
                <div className="empty-state-icon">👤</div>
                <div className="empty-state-title">No Profile Yet</div>
                <div className="empty-state-desc">Start a search to generate a profile narrative</div>
            </div>
        )
    }

    const personal = profile.personal || {}
    const professional = profile.professional || {}
    const contact = profile.contact || {}
    const footprint = profile.digital_footprint || {}
    const confidence = profile.confidence_score || 0

    const confidenceClass = confidence >= 0.7 ? 'confidence-high' :
        confidence >= 0.4 ? 'confidence-medium' : 'confidence-low'

    const initials = (personal.full_name || 'U')
        .split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase()

    return (
        <div style={{ maxWidth: 800, margin: '0 auto' }}>
            {/* Header */}
            <div className="profile-header">
                <div className="profile-avatar-placeholder">{initials}</div>
                <div>
                    <div className="profile-name">{personal.full_name || 'Unknown'}</div>
                    <div className="profile-headline">
                        {professional.current_role && professional.company
                            ? `${professional.current_role} at ${professional.company}`
                            : professional.current_role || professional.company || personal.location || 'No headline available'}
                    </div>
                    <span className={`profile-confidence ${confidenceClass}`}>
                        {confidence >= 0.7 ? '✓' : confidence >= 0.4 ? '~' : '?'}{' '}
                        {Math.round(confidence * 100)}% confidence
                    </span>
                </div>
            </div>

            {/* Narrative */}
            {profile.narrative && (
                <div className="card profile-section">
                    <div className="profile-section-title">📝 Intelligence Narrative</div>
                    <div className="profile-narrative">{profile.narrative}</div>
                </div>
            )}

            {/* Personal */}
            <div className="card profile-section">
                <div className="profile-section-title">👤 Personal Information</div>
                <div className="info-grid">
                    {personal.full_name && <InfoItem label="Full Name" value={personal.full_name} />}
                    {personal.age_range && <InfoItem label="Age Range" value={personal.age_range} />}
                    {personal.location && <InfoItem label="Location" value={personal.location} />}
                    {personal.nationality && <InfoItem label="Nationality" value={personal.nationality} />}
                </div>
                {personal.interests && personal.interests.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Interests</div>
                        <div className="tag-list">
                            {personal.interests.map((i, idx) => <span key={idx} className="tag">{i}</span>)}
                        </div>
                    </div>
                )}
            </div>

            {/* Professional */}
            <div className="card profile-section">
                <div className="profile-section-title">💼 Professional Profile</div>
                <div className="info-grid">
                    {professional.current_role && <InfoItem label="Current Role" value={professional.current_role} />}
                    {professional.company && <InfoItem label="Company" value={professional.company} />}
                    {professional.industry && <InfoItem label="Industry" value={professional.industry} />}
                    {professional.experience_years && <InfoItem label="Experience" value={professional.experience_years} />}
                </div>
                {professional.career_trajectory && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Career Trajectory</div>
                        <div style={{ fontSize: 14, color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                            {professional.career_trajectory}
                        </div>
                    </div>
                )}
                {professional.skills && professional.skills.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Skills</div>
                        <div className="tag-list">
                            {professional.skills.map((s, idx) => <span key={idx} className="tag">{s}</span>)}
                        </div>
                    </div>
                )}
                {professional.education && professional.education.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Education</div>
                        {professional.education.map((edu, idx) => (
                            <div key={idx} style={{ fontSize: 14, color: 'var(--text-secondary)', padding: '4px 0' }}>
                                🎓 {typeof edu === 'string' ? edu : `${edu.degree || ''} ${edu.school || edu.name || ''}`}
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Contact */}
            <div className="card profile-section">
                <div className="profile-section-title">📧 Contact Information</div>
                <div className="info-grid">
                    {contact.emails?.map((e, i) => <InfoItem key={`e${i}`} label={`Email ${i + 1}`} value={e} />)}
                    {contact.phones?.map((p, i) => <InfoItem key={`p${i}`} label={`Phone ${i + 1}`} value={p} />)}
                    {contact.addresses?.map((a, i) => <InfoItem key={`a${i}`} label={`Address ${i + 1}`} value={a} />)}
                    {contact.websites?.map((w, i) =>
                        <InfoItem key={`w${i}`} label={`Website ${i + 1}`}
                            value={<a href={w} target="_blank" rel="noopener noreferrer">{w}</a>} />
                    )}
                </div>
                {contact.social_profiles && contact.social_profiles.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Social Profiles</div>
                        {contact.social_profiles.map((url, idx) => (
                            <div key={idx} style={{ padding: '2px 0' }}>
                                <a href={url} target="_blank" rel="noopener noreferrer" style={{ fontSize: 13 }}>{url}</a>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Digital Footprint */}
            <div className="card profile-section">
                <div className="profile-section-title">🌐 Digital Footprint</div>
                <div className="info-grid">
                    {footprint.total_accounts_found > 0 && <InfoItem label="Accounts Found" value={footprint.total_accounts_found} />}
                    {footprint.activity_level && <InfoItem label="Activity Level" value={footprint.activity_level} />}
                    {footprint.online_since && <InfoItem label="Online Since" value={footprint.online_since} />}
                </div>
                {footprint.platforms && footprint.platforms.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                        <div className="info-label">Platforms</div>
                        <div className="tag-list">
                            {footprint.platforms.map((p, idx) => <span key={idx} className="tag">{p}</span>)}
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}

function InfoItem({ label, value }) {
    if (!value) return null
    return (
        <div className="info-item">
            <div className="info-label">{label}</div>
            <div className="info-value">{value}</div>
        </div>
    )
}
