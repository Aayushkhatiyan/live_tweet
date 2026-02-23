'use client';

import { useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const PRESETS = [
    { label: '😂 Joy', text: 'This is the best day of my life! I am so incredibly happy and grateful right now!', country: 'US' },
    { label: '😢 Sadness', text: 'I feel so lonely and hopeless today. Nothing seems to go right anymore.', country: 'GB' },
    { label: '😡 Anger', text: 'This is absolutely unacceptable! I am furious about how they handled this situation!', country: 'US' },
    { label: '😱 Fear', text: 'I am terrified about what is going to happen next. The uncertainty is unbearable.', country: 'AU' },
    { label: '😏 Sarcasm', text: 'Oh great, another "amazing" product launch. Because that always goes perfectly. 🙄', country: 'GB' },
    { label: '🤩 Anticipation', text: 'I cannot wait for tomorrow! So excited about what is coming, this will be epic!', country: 'CA' },
    { label: '📈 Drift Trigger', text: 'Everything is terrible, the worst outcome, complete disaster, catastrophic failure, absolutely horrible!', country: 'US' },
    { label: '🌍 India', text: 'Feeling absolutely wonderful today! The weather is perfect and life is beautiful.', country: 'IN' },
];

const COUNTRIES = [
    { code: 'US', flag: '🇺🇸', name: 'United States' },
    { code: 'GB', flag: '🇬🇧', name: 'United Kingdom' },
    { code: 'IN', flag: '🇮🇳', name: 'India' },
    { code: 'AU', flag: '🇦🇺', name: 'Australia' },
    { code: 'CA', flag: '🇨🇦', name: 'Canada' },
    { code: 'DE', flag: '🇩🇪', name: 'Germany' },
    { code: 'BR', flag: '🇧🇷', name: 'Brazil' },
    { code: 'JP', flag: '🇯🇵', name: 'Japan' },
];

export default function InjectPanel() {
    const [text, setText] = useState('');
    const [country, setCountry] = useState('US');
    const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
    const [lastSent, setLastSent] = useState('');

    const inject = async (t = text, c = country) => {
        if (!t.trim()) return;
        setStatus('loading');
        setLastSent(t.trim());
        try {
            const res = await fetch(`${API}/debug/inject`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: t.trim(), country_code: c }),
            });
            if (!res.ok) throw new Error();
            setStatus('success');
            setText('');
            setTimeout(() => setStatus('idle'), 3000);
        } catch {
            setStatus('error');
            setTimeout(() => setStatus('idle'), 3000);
        }
    };

    const injectPreset = (p: typeof PRESETS[0]) => {
        setText(p.text);
        setCountry(p.country);
        inject(p.text, p.country);
    };

    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            {/* ── Status feedback ──────────────────────────────────── */}
            {status === 'success' && (
                <div style={{
                    background: 'rgba(16,185,129,0.08)',
                    border: '1px solid rgba(16,185,129,0.35)',
                    borderLeft: '3px solid #10b981',
                    borderRadius: 10,
                    padding: '10px 14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 10,
                    animation: 'slideInTop 0.4s cubic-bezier(0.34, 1.56, 0.64, 1)',
                }}>
                    <span style={{ fontSize: '1.1rem' }}>✅</span>
                    <div>
                        <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#10b981' }}>Tweet injected! Check the Live Feed above ↑</div>
                        <div style={{ fontSize: '0.65rem', color: '#6b7280', marginTop: 2, fontFamily: 'monospace' }}>
                            "{lastSent.slice(0, 60)}{lastSent.length > 60 ? '…' : ''}"
                        </div>
                    </div>
                </div>
            )}
            {status === 'error' && (
                <div style={{
                    background: 'rgba(239,68,68,0.08)',
                    border: '1px solid rgba(239,68,68,0.35)',
                    borderLeft: '3px solid #ef4444',
                    borderRadius: 10,
                    padding: '10px 14px',
                    fontSize: '0.75rem',
                    color: '#ef4444',
                }}>
                    ❌ Failed to connect to backend. Is it running on port 8000?
                </div>
            )}

            {/* ── Textarea + country ──────────────────────────────── */}
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end' }}>
                <div style={{ flex: 1 }}>
                    <label style={{ fontSize: '0.65rem', fontWeight: 700, color: '#8ba3c7', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'block', marginBottom: 6 }}>
                        Your Tweet / Message
                    </label>
                    <textarea
                        value={text}
                        onChange={e => setText(e.target.value)}
                        onKeyDown={e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) inject(); }}
                        placeholder="Type any text — english works best. Ctrl+Enter to inject…"
                        rows={3}
                        style={{
                            width: '100%',
                            background: 'rgba(10,20,40,0.8)',
                            border: '1px solid rgba(59,130,246,0.25)',
                            borderRadius: 10,
                            padding: '10px 14px',
                            color: '#f0f8ff',
                            fontSize: '0.82rem',
                            lineHeight: 1.5,
                            fontFamily: 'inherit',
                            resize: 'vertical',
                            transition: 'border-color 0.2s, box-shadow 0.2s',
                        }}
                        onFocus={e => {
                            e.target.style.borderColor = 'rgba(59,130,246,0.6)';
                            e.target.style.boxShadow = '0 0 0 3px rgba(59,130,246,0.12), 0 0 20px rgba(59,130,246,0.15)';
                        }}
                        onBlur={e => {
                            e.target.style.borderColor = 'rgba(59,130,246,0.25)';
                            e.target.style.boxShadow = 'none';
                        }}
                    />
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    <label style={{ fontSize: '0.65rem', fontWeight: 700, color: '#8ba3c7', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                        Country
                    </label>
                    <select
                        value={country}
                        onChange={e => setCountry(e.target.value)}
                        style={{
                            background: 'rgba(10,20,40,0.8)',
                            border: '1px solid rgba(59,130,246,0.25)',
                            borderRadius: 10,
                            padding: '8px 12px',
                            color: '#f0f8ff',
                            fontSize: '0.8rem',
                            cursor: 'pointer',
                            width: 155,
                        }}
                    >
                        {COUNTRIES.map(c => (
                            <option key={c.code} value={c.code}>{c.flag} {c.name}</option>
                        ))}
                    </select>

                    <button
                        onClick={() => inject()}
                        disabled={!text.trim() || status === 'loading'}
                        style={{
                            background: status === 'loading'
                                ? 'rgba(59,130,246,0.3)'
                                : 'linear-gradient(135deg, #3b82f6, #8b5cf6)',
                            border: 'none',
                            borderRadius: 10,
                            padding: '10px 18px',
                            color: '#fff',
                            fontWeight: 800,
                            fontSize: '0.82rem',
                            cursor: !text.trim() || status === 'loading' ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            gap: 7,
                            transition: 'all 0.2s',
                            boxShadow: status !== 'loading' ? '0 0 20px rgba(59,130,246,0.4), 0 4px 12px rgba(0,0,0,0.3)' : 'none',
                            letterSpacing: '0.02em',
                            opacity: !text.trim() ? 0.5 : 1,
                        }}
                        onMouseEnter={e => { if (text.trim()) (e.target as HTMLButtonElement).style.transform = 'scale(1.04)'; }}
                        onMouseLeave={e => { (e.target as HTMLButtonElement).style.transform = 'scale(1)'; }}
                    >
                        {status === 'loading' ? (
                            <><span style={{ display: 'inline-block', animation: 'spin 1s linear infinite' }}>⟳</span> Sending…</>
                        ) : (
                            <>▶ Inject</>
                        )}
                    </button>
                </div>
            </div>

            {/* ── Presets ─────────────────────────────────────────── */}
            <div>
                <div style={{ fontSize: '0.65rem', fontWeight: 700, color: '#8ba3c7', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 8 }}>
                    ⚡ Quick Presets — one click to test
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 7 }}>
                    {PRESETS.map(p => (
                        <button
                            key={p.label}
                            onClick={() => injectPreset(p)}
                            style={{
                                background: 'rgba(59,130,246,0.07)',
                                border: '1px solid rgba(59,130,246,0.2)',
                                borderRadius: 8,
                                padding: '5px 12px',
                                color: '#93c5fd',
                                fontSize: '0.72rem',
                                fontWeight: 600,
                                cursor: 'pointer',
                                transition: 'all 0.2s',
                                fontFamily: 'inherit',
                            }}
                            onMouseEnter={e => {
                                const el = e.currentTarget;
                                el.style.background = 'rgba(59,130,246,0.18)';
                                el.style.borderColor = 'rgba(59,130,246,0.5)';
                                el.style.color = '#fff';
                                el.style.transform = 'translateY(-2px)';
                                el.style.boxShadow = '0 4px 12px rgba(59,130,246,0.2)';
                            }}
                            onMouseLeave={e => {
                                const el = e.currentTarget;
                                el.style.background = 'rgba(59,130,246,0.07)';
                                el.style.borderColor = 'rgba(59,130,246,0.2)';
                                el.style.color = '#93c5fd';
                                el.style.transform = 'translateY(0)';
                                el.style.boxShadow = 'none';
                            }}
                        >
                            {p.label}
                        </button>
                    ))}
                </div>
            </div>
        </div>
    );
}
