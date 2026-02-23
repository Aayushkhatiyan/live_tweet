'use client';
import {
    Radar, RadarChart, PolarGrid, PolarAngleAxis,
    PolarRadiusAxis, ResponsiveContainer, Tooltip
} from 'recharts';
import type { EnrichedTweet } from '@/hooks/useLiveFeed';

const EMOTIONS = ['joy', 'trust', 'fear', 'surprise', 'sadness', 'disgust', 'anger', 'anticipation'];

const EMOTION_COLORS: Record<string, string> = {
    joy: '#f59e0b', trust: '#10b981', fear: '#8b5cf6', surprise: '#06b6d4',
    sadness: '#3b82f6', disgust: '#84cc16', anger: '#ef4444', anticipation: '#f97316',
};

interface Props { tweets: EnrichedTweet[] }

export default function EmotionRadar({ tweets }: Props) {
    // Average emotion scores across all recent tweets
    const averaged = EMOTIONS.reduce((acc, e) => {
        const key = e as keyof typeof tweets[0]['emotion_scores'];
        const avg = tweets.length > 0
            ? tweets.reduce((s, t) => s + (t.emotion_scores[key] || 0), 0) / tweets.length
            : 0;
        return [...acc, {
            emotion: e.charAt(0).toUpperCase() + e.slice(1),
            value: Math.round(avg * 100),
        }];
    }, [] as { emotion: string; value: number }[]);

    // Dominant emotion
    const dominant = averaged.reduce((a, b) => a.value > b.value ? a : b, averaged[0]);

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">🎭 Emotion Radar</span>
                {dominant && (
                    <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>
                        Dominant: <strong style={{ color: EMOTION_COLORS[dominant.emotion.toLowerCase()] }}>
                            {dominant.emotion}
                        </strong>
                    </span>
                )}
            </div>
            <div className="card-body" style={{ padding: '0 12px 16px' }}>
                {tweets.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                        Awaiting tweets…
                    </div>
                ) : (
                    <ResponsiveContainer width="100%" height={280}>
                        <RadarChart data={averaged} margin={{ top: 10, right: 30, bottom: 10, left: 30 }}>
                            <PolarGrid gridType="polygon" stroke="rgba(59,130,246,0.15)" />
                            <PolarAngleAxis
                                dataKey="emotion"
                                tick={{ fill: '#8ba3c7', fontSize: 11, fontWeight: 500 }}
                            />
                            <PolarRadiusAxis
                                angle={90}
                                domain={[0, 100]}
                                tick={{ fill: '#4a6380', fontSize: 9 }}
                                tickCount={4}
                            />
                            <Radar
                                name="Emotion"
                                dataKey="value"
                                stroke="#3b82f6"
                                fill="#3b82f6"
                                fillOpacity={0.2}
                                strokeWidth={2}
                            />
                            <Tooltip
                                contentStyle={{
                                    background: 'rgba(13,24,41,0.95)',
                                    border: '1px solid rgba(59,130,246,0.3)',
                                    borderRadius: '8px',
                                    fontSize: '0.75rem',
                                    color: '#f0f6ff',
                                }}
                                formatter={(v: number) => [`${v}%`, 'Intensity']}
                            />
                        </RadarChart>
                    </ResponsiveContainer>
                )}

                {/* Emotion legend */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                    {EMOTIONS.map(e => (
                        <span key={e} style={{
                            fontSize: '0.62rem', display: 'flex', alignItems: 'center', gap: '4px',
                            color: 'var(--text-secondary)',
                        }}>
                            <span style={{ width: 8, height: 8, borderRadius: '50%', background: EMOTION_COLORS[e], display: 'inline-block' }} />
                            {e.charAt(0).toUpperCase() + e.slice(1)}
                        </span>
                    ))}
                </div>
            </div>
        </div>
    );
}
