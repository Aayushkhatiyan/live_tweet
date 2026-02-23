'use client';

import { useEffect, useRef } from 'react';

interface Tweet {
    id: string;
    raw_text: string;
    final_sentiment: string;
    final_confidence: number;
    dominant_emotion: string;
    is_sarcastic: boolean;
    country_code?: string;
    vader_compound: number;
    source?: string;
}

interface Props {
    tweets: Tweet[];
    totalCount: number;
    connected: boolean;
}

const FLAG: Record<string, string> = {
    US: '🇺🇸', GB: '🇬🇧', IN: '🇮🇳', AU: '🇦🇺', CA: '🇨🇦', DE: '🇩🇪',
    FR: '🇫🇷', JP: '🇯🇵', BR: '🇧🇷', NG: '🇳🇬', ZA: '🇿🇦', MX: '🇲🇽',
    CN: '🇨🇳', AR: '🇦🇷', KR: '🇰🇷', IT: '🇮🇹', RU: '🇷🇺', XX: '🌍',
};

const EMOTION_EMOJI: Record<string, string> = {
    joy: '😄', trust: '🤝', fear: '😨', surprise: '😲',
    sadness: '😢', disgust: '🤢', anger: '😡', anticipation: '⏳', neutral: '😐',
};

const SENT_COLOR: Record<string, string> = {
    positive: '#10b981', negative: '#ef4444', neutral: '#6b7280',
};

export default function LiveFeed({ tweets, totalCount, connected }: Props) {
    const listRef = useRef<HTMLDivElement>(null);

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
            {/* Connection status bar */}
            <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '8px 16px',
                borderBottom: '1px solid rgba(59,130,246,0.1)',
                background: 'rgba(59,130,246,0.03)',
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                    <div style={{
                        width: 8, height: 8, borderRadius: '50%',
                        background: connected ? '#10b981' : '#ef4444',
                        boxShadow: connected ? '0 0 8px #10b981' : '0 0 8px #ef4444',
                        animation: 'livePulse 1.5s ease-in-out infinite',
                    }} />
                    <span style={{ fontSize: '0.7rem', fontWeight: 700, color: connected ? '#10b981' : '#ef4444' }}>
                        {connected ? 'STREAM CONNECTED' : 'CONNECTING…'}
                    </span>
                </div>
                <span style={{ fontSize: '0.65rem', color: '#4a6380', fontFamily: 'monospace' }}>
                    {totalCount.toLocaleString()} processed
                </span>
            </div>

            {/* Tweet list */}
            <div ref={listRef} className="feed-list" style={{ padding: '10px 12px', flex: 1 }}>
                {tweets.length === 0 ? (
                    <div style={{
                        textAlign: 'center', padding: '40px 20px',
                        color: '#4a6380', fontSize: '0.8rem',
                    }}>
                        <div style={{ fontSize: '2rem', marginBottom: 10 }}>
                            {connected ? '📡' : '⏳'}
                        </div>
                        {connected ? 'Waiting for first tweet…' : 'Connecting to stream…'}
                        <div style={{ fontSize: '0.65rem', marginTop: 6, color: '#2d4060' }}>
                            Make sure the backend is running on port 8000
                        </div>
                    </div>
                ) : (
                    tweets.map((t) => (
                        <TweetCard key={t.id} tweet={t} />
                    ))
                )}
            </div>
        </div>
    );
}

function TweetCard({ tweet: t }: { tweet: Tweet }) {
    const color = SENT_COLOR[t.final_sentiment] || '#6b7280';
    const isInjected = t.source === 'injected';

    return (
        <div
            className={`tweet-card ${t.final_sentiment}`}
            style={{
                borderColor: isInjected ? 'rgba(139,92,246,0.4)' : undefined,
                background: isInjected ? 'rgba(139,92,246,0.06)' : undefined,
            }}
        >
            {/* Injected indicator */}
            {isInjected && (
                <div style={{
                    display: 'inline-flex', alignItems: 'center', gap: 4,
                    background: 'rgba(139,92,246,0.15)', border: '1px solid rgba(139,92,246,0.4)',
                    borderRadius: 6, padding: '1px 7px', marginBottom: 5,
                    fontSize: '0.6rem', fontWeight: 800, color: '#a78bfa',
                    letterSpacing: '0.06em', textTransform: 'uppercase',
                }}>
                    <span style={{ display: 'inline-block', width: 5, height: 5, borderRadius: '50%', background: '#a78bfa', boxShadow: '0 0 6px #a78bfa' }} />
                    YOU INJECTED THIS
                </div>
            )}

            {/* Pills row */}
            <div className="tweet-meta">
                {/* Sentiment */}
                <span className={`pill pill-${t.final_sentiment}`}>
                    {t.final_sentiment === 'positive' ? '▲' : t.final_sentiment === 'negative' ? '▼' : '●'} {t.final_sentiment}
                </span>

                {/* Emotion */}
                {t.dominant_emotion && t.dominant_emotion !== 'neutral' && (
                    <span className="pill" style={{
                        background: 'rgba(59,130,246,0.1)', color: '#93c5fd',
                        border: '1px solid rgba(59,130,246,0.25)',
                    }}>
                        {EMOTION_EMOJI[t.dominant_emotion] || '💫'} {t.dominant_emotion}
                    </span>
                )}

                {/* Sarcasm */}
                {t.is_sarcastic && (
                    <span className="pill pill-sarcasm">😏 sarcasm</span>
                )}

                {/* Confidence */}
                <span style={{ fontSize: '0.6rem', color: '#4a6380', marginLeft: 'auto', fontFamily: 'monospace' }}>
                    {Math.round(t.final_confidence * 100)}%
                </span>
            </div>

            {/* Tweet text */}
            <div className="tweet-text">{t.raw_text}</div>

            {/* Footer */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <span style={{ fontSize: '0.62rem', color: '#2d4060' }}>
                    {FLAG[t.country_code || 'XX'] || '🌍'} {t.country_code || 'XX'}
                </span>
                {/* VADER compound bar */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span style={{ fontSize: '0.58rem', color: '#4a6380', fontFamily: 'monospace' }}>VADER</span>
                    <div style={{ width: 50, height: 4, background: 'rgba(59,130,246,0.1)', borderRadius: 2, overflow: 'hidden' }}>
                        <div style={{
                            height: '100%',
                            width: `${Math.abs(t.vader_compound) * 50 + 50}%`,
                            background: t.vader_compound > 0 ? '#10b981' : t.vader_compound < 0 ? '#ef4444' : '#6b7280',
                            borderRadius: 2,
                            transition: 'width 0.5s',
                        }} />
                    </div>
                    <span style={{ fontSize: '0.58rem', color: '#4a6380', fontFamily: 'monospace', minWidth: 30 }}>
                        {t.vader_compound.toFixed(2)}
                    </span>
                </div>
            </div>
        </div>
    );
}
