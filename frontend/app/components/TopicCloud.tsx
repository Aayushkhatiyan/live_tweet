'use client';
import { useEffect, useState } from 'react';

interface Topic {
    topic_id: number; label: string; keywords: string[];
    tweet_count: number; avg_sentiment: number; dominant_emotion: string;
}

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const EMOTION_COLORS: Record<string, string> = {
    joy: '#f59e0b', trust: '#10b981', fear: '#8b5cf6', surprise: '#06b6d4',
    sadness: '#3b82f6', disgust: '#84cc16', anger: '#ef4444', anticipation: '#f97316',
    neutral: '#6b7280',
};

export default function TopicCloud() {
    const [topics, setTopics] = useState<Topic[]>([]);

    useEffect(() => {
        const fetchTopics = async () => {
            try {
                const res = await fetch(`${API}/analytics/topics`);
                if (res.ok) setTopics(await res.json());
            } catch (_) { }
        };
        fetchTopics();
        const interval = setInterval(fetchTopics, 8000);
        return () => clearInterval(interval);
    }, []);

    const maxCount = Math.max(...topics.map(t => t.tweet_count), 1);

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">🔍 Trending Topics</span>
                <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>Updated every 8s</span>
            </div>
            <div className="card-body">
                {topics.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '28px', color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                        Clustering in progress…
                    </div>
                ) : (
                    <div className="topic-list">
                        {topics.map((t) => {
                            const emoColor = EMOTION_COLORS[t.dominant_emotion] || 'var(--blue-500)';
                            return (
                                <div key={t.topic_id} className="topic-row">
                                    <div style={{ minWidth: '130px' }}>
                                        <div className="topic-name" style={{ color: 'var(--text-primary)' }}>
                                            {t.label}
                                        </div>
                                        <div style={{ fontSize: '0.6rem', color: emoColor, marginTop: '2px' }}>
                                            {t.dominant_emotion} · {t.avg_sentiment >= 0 ? '+' : ''}{t.avg_sentiment.toFixed(2)}
                                        </div>
                                    </div>
                                    <div className="topic-bar-track">
                                        <div
                                            className="topic-bar-fill"
                                            style={{
                                                width: `${(t.tweet_count / maxCount) * 100}%`,
                                                background: `linear-gradient(90deg, ${emoColor}88, ${emoColor})`,
                                            }}
                                        />
                                    </div>
                                    <div className="topic-count">{t.tweet_count}</div>
                                </div>
                            );
                        })}
                    </div>
                )}

                {/* Keyword tags */}
                {topics.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '14px' }}>
                        {topics.flatMap(t => t.keywords.slice(0, 2)).map((kw, i) => (
                            <span key={i} style={{
                                background: 'rgba(59,130,246,0.08)', border: '1px solid rgba(59,130,246,0.2)',
                                borderRadius: '6px', padding: '2px 8px',
                                fontSize: '0.65rem', color: 'var(--text-secondary)',
                            }}>
                                #{kw}
                            </span>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
