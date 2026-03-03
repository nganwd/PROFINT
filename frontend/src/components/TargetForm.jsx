import { useState } from 'react'

const INITIAL_FORM = {
    full_name: '',
    aliases: '',
    emails: '',
    phones: '',
    usernames: '',
    workplace: '',
    job_title: '',
    school: '',
    location: '',
    age: '',
    keywords: '',
    friends: '',
    gemini_api_key: '',
}

export default function TargetForm({ onSubmit, isRunning }) {
    const [form, setForm] = useState(INITIAL_FORM)

    const update = (field, value) => setForm(prev => ({ ...prev, [field]: value }))

    const handleSubmit = (e) => {
        e.preventDefault()
        const payload = {
            full_name: form.full_name.trim(),
            aliases: form.aliases.split(',').map(s => s.trim()).filter(Boolean),
            emails: form.emails.split(',').map(s => s.trim()).filter(Boolean),
            phones: form.phones.split(',').map(s => s.trim()).filter(Boolean),
            usernames: form.usernames.split(',').map(s => s.trim()).filter(Boolean),
            workplace: form.workplace.trim(),
            job_title: form.job_title.trim(),
            school: form.school.trim(),
            location: form.location.trim(),
            age: form.age ? parseInt(form.age) : null,
            keywords: form.keywords.split(',').map(s => s.trim()).filter(Boolean),
            friends: form.friends.split(',').map(s => s.trim()).filter(Boolean),
            gemini_api_key: form.gemini_api_key.trim(),
        }
        onSubmit(payload)
    }

    const hasMinimumInfo = form.full_name.trim() || form.emails.trim() || form.usernames.trim()

    return (
        <div style={{ maxWidth: 720, margin: '0 auto' }}>
            <div className="disclaimer">
                <strong>⚠ Legal Disclaimer:</strong> This tool only collects publicly available information.
                It does not bypass authentication, access private profiles, or circumvent technical protections.
                By using this tool, you accept responsibility for compliance with applicable laws and platform policies.
            </div>

            <form onSubmit={handleSubmit}>
                <div className="card" style={{ marginBottom: 16 }}>
                    <div className="card-header">
                        <div>
                            <div className="card-title">👤 Target Identity</div>
                            <div className="card-subtitle">Primary information about the person</div>
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Full Name *</label>
                        <input className="form-input" placeholder="e.g. John Smith"
                            value={form.full_name} onChange={e => update('full_name', e.target.value)} />
                    </div>

                    <div className="form-row">
                        <div className="form-group">
                            <label className="form-label">Known Aliases</label>
                            <input className="form-input" placeholder="e.g. Johnny, J. Smith"
                                value={form.aliases} onChange={e => update('aliases', e.target.value)} />
                            <div className="form-hint">Comma-separated</div>
                        </div>
                        <div className="form-group">
                            <label className="form-label">Age</label>
                            <input className="form-input" type="number" placeholder="e.g. 30"
                                value={form.age} onChange={e => update('age', e.target.value)} />
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Location</label>
                        <input className="form-input" placeholder="e.g. Singapore, New York"
                            value={form.location} onChange={e => update('location', e.target.value)} />
                    </div>
                </div>

                <div className="card" style={{ marginBottom: 16 }}>
                    <div className="card-header">
                        <div>
                            <div className="card-title">📧 Contact Information</div>
                            <div className="card-subtitle">Any known contact details</div>
                        </div>
                    </div>

                    <div className="form-row">
                        <div className="form-group">
                            <label className="form-label">Email Addresses</label>
                            <input className="form-input" placeholder="e.g. john@example.com"
                                value={form.emails} onChange={e => update('emails', e.target.value)} />
                            <div className="form-hint">Comma-separated</div>
                        </div>
                        <div className="form-group">
                            <label className="form-label">Phone Numbers</label>
                            <input className="form-input" placeholder="e.g. +65 9123 4567"
                                value={form.phones} onChange={e => update('phones', e.target.value)} />
                            <div className="form-hint">Comma-separated</div>
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Known Usernames / Social Handles</label>
                        <input className="form-input" placeholder="e.g. johnsmith, jsmith_dev, @john.smith"
                            value={form.usernames} onChange={e => update('usernames', e.target.value)} />
                        <div className="form-hint">Comma-separated — these will be checked across 50+ platforms</div>
                    </div>
                </div>

                <div className="card" style={{ marginBottom: 16 }}>
                    <div className="card-header">
                        <div>
                            <div className="card-title">💼 Professional Information</div>
                            <div className="card-subtitle">Workplace and education details help narrow the search</div>
                        </div>
                    </div>

                    <div className="form-row">
                        <div className="form-group">
                            <label className="form-label">Workplace / Company</label>
                            <input className="form-input" placeholder="e.g. Acme Corp"
                                value={form.workplace} onChange={e => update('workplace', e.target.value)} />
                        </div>
                        <div className="form-group">
                            <label className="form-label">Job Title</label>
                            <input className="form-input" placeholder="e.g. Software Engineer"
                                value={form.job_title} onChange={e => update('job_title', e.target.value)} />
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">School / University</label>
                        <input className="form-input" placeholder="e.g. National University of Singapore"
                            value={form.school} onChange={e => update('school', e.target.value)} />
                    </div>
                </div>

                <div className="card" style={{ marginBottom: 16 }}>
                    <div className="card-header">
                        <div>
                            <div className="card-title">🔍 Additional Context</div>
                            <div className="card-subtitle">Any extra information to help narrow the search</div>
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Known Associates / Friends</label>
                        <input className="form-input" placeholder="e.g. Jane Doe, Bob Wilson"
                            value={form.friends} onChange={e => update('friends', e.target.value)} />
                        <div className="form-hint">Comma-separated names of known connections</div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Keywords</label>
                        <textarea className="form-textarea" placeholder="e.g. cybersecurity, marathon runner, photography, open source contributor"
                            value={form.keywords} onChange={e => update('keywords', e.target.value)} />
                        <div className="form-hint">Comma-separated keywords to help identify and verify the target</div>
                    </div>
                </div>

                <div className="card" style={{ marginBottom: 24 }}>
                    <div className="card-header">
                        <div>
                            <div className="card-title">🔑 API Configuration</div>
                            <div className="card-subtitle">Required for LLM-powered analysis</div>
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Gemini API Key *</label>
                        <input className="form-input" type="password" placeholder="Your Google Gemini API key"
                            value={form.gemini_api_key} onChange={e => update('gemini_api_key', e.target.value)} />
                        <div className="form-hint">Get one free at ai.google.dev — used for search strategy, identity correlation, and narrative generation</div>
                    </div>
                </div>

                <button type="submit" className="btn btn-primary btn-lg" style={{ width: '100%' }}
                    disabled={!hasMinimumInfo || !form.gemini_api_key.trim() || isRunning}>
                    {isRunning ? <><span className="spinner" /> Searching...</> : '🔍 Start OSINT Search'}
                </button>
            </form>
        </div>
    )
}
