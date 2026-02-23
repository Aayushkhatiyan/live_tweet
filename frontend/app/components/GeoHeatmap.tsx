'use client';
import { useEffect, useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface GeoEntry {
    country_code: string; avg_sentiment: number; tweet_count: number;
    dominant_emotion: string; breakdown: Record<string, number>;
}

// Colour scale: red (−1) → grey (0) → green (+1)
function sentimentToColor(val: number): string {
    if (val > 0.1) {
        const g = Math.round(100 + val * 85);
        return `rgba(16,${g},129,${0.4 + val * 0.5})`;
    } else if (val < -0.1) {
        const r = Math.round(200 + Math.abs(val) * 55);
        return `rgba(${r},68,68,${0.4 + Math.abs(val) * 0.5})`;
    }
    return 'rgba(107,114,128,0.4)';
}

const COUNTRY_FLAGS: Record<string, string> = {
    US: '🇺🇸', GB: '🇬🇧', CA: '🇨🇦', AU: '🇦🇺', IN: '🇮🇳',
    DE: '🇩🇪', FR: '🇫🇷', JP: '🇯🇵', BR: '🇧🇷', KR: '🇰🇷',
    SG: '🇸🇬', NL: '🇳🇱', NG: '🇳🇬', ZA: '🇿🇦', CN: '🇨🇳',
    MX: '🇲🇽', SE: '🇸🇪', PH: '🇵🇭', PK: '🇵🇰', AR: '🇦🇷',
};

export default function GeoHeatmap() {
    const [geo, setGeo] = useState<GeoEntry[]>([]);

    useEffect(() => {
        const fetch_ = async () => {
            try {
                const res = await fetch(`${API}/analytics/geo`);
                if (res.ok) setGeo(await res.json());
            } catch (_) { }
        };
        fetch_();
        const t = setInterval(fetch_, 6000);
        return () => clearInterval(t);
    }, []);

    return (
        <div className="card span-2">
            <div className="card-header">
                <span className="card-title">🌍 Global Sentiment Heatmap</span>
                <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>{geo.length} active countries</span>
            </div>
            <div className="card-body" style={{ padding: '16px' }}>
                {geo.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                        Awaiting geo data…
                    </div>
                ) : (
                    <>
                        {/* Bubble grid */}
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', justifyContent: 'center' }}>
                            {geo.slice(0, 20).map((g) => {
                                const size = 56 + Math.min(g.tweet_count, 50);
                                return (
                                    <div
                                        key={g.country_code}
                                        title={`${g.country_code}: avg sentiment ${g.avg_sentiment.toFixed(2)}, ${g.tweet_count} tweets`}
                                        style={{
                                            width: size, height: size,
                                            borderRadius: '50%',
                                            background: sentimentToColor(g.avg_sentiment),
                                            border: `2px solid ${g.avg_sentiment > 0.1 ? 'rgba(16,185,129,0.4)' : g.avg_sentiment < -0.1 ? 'rgba(239,68,68,0.4)' : 'rgba(107,114,128,0.3)'}`,
                                            display: 'flex', flexDirection: 'column',
                                            alignItems: 'center', justifyContent: 'center',
                                            cursor: 'default',
                                            transition: 'transform 0.3s',
                                            boxShadow: `0 0 ${20 + g.tweet_count}px ${sentimentToColor(g.avg_sentiment)}`,
                                        }}
                                        onMouseOver={e => (e.currentTarget.style.transform = 'scale(1.12)')}
                                        onMouseOut={e => (e.currentTarget.style.transform = 'scale(1)')}
                                    >
                                        <span style={{ fontSize: size > 70 ? '1.4rem' : '1.1rem' }}>
                                            {COUNTRY_FLAGS[g.country_code] || '🌐'}
                                        </span>
                                        <span style={{ fontSize: '0.55rem', fontWeight: 700, color: '#f0f6ff', marginTop: '1px' }}>
                                            {g.avg_sentiment.toFixed(2)}
                                        </span>
                                    </div>
                                );
                            })}
                        </div>

                        {/* Legend */}
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '16px', marginTop: '16px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.68rem', color: 'var(--text-secondary)' }}>
                                <span style={{ width: 12, height: 12, borderRadius: '50%', background: 'rgba(239,68,68,0.6)', display: 'inline-block' }} />
                                Negative
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.68rem', color: 'var(--text-secondary)' }}>
                                <span style={{ width: 12, height: 12, borderRadius: '50%', background: 'rgba(107,114,128,0.5)', display: 'inline-block' }} />
                                Neutral
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.68rem', color: 'var(--text-secondary)' }}>
                                <span style={{ width: 12, height: 12, borderRadius: '50%', background: 'rgba(16,185,129,0.6)', display: 'inline-block' }} />
                                Positive
                            </div>
                            <div style={{ fontSize: '0.63rem', color: 'var(--text-muted)', marginLeft: '8px' }}>
                                Bubble size ∝ tweet volume
                            </div>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}
