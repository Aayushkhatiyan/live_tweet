'use client';
import type { EnrichedTweet } from '@/hooks/useLiveFeed';

interface Props { tweets: EnrichedTweet[] }

export default function SentimentGauge({ tweets }: Props) {
    const pos = tweets.filter(t => t.final_sentiment === 'positive').length;
    const neg = tweets.filter(t => t.final_sentiment === 'negative').length;
    const neu = tweets.filter(t => t.final_sentiment === 'neutral').length;
    const total = tweets.length || 1;
    const posP = Math.round((pos / total) * 100);
    const negP = Math.round((neg / total) * 100);
    const neuP = 100 - posP - negP;

    const avgNumeric = tweets.length > 0
        ? tweets.reduce((s, t) => s + t.sentiment_numeric, 0) / tweets.length
        : 0;
    const moodLabel = avgNumeric > 0.1 ? '😊 Positive' : avgNumeric < -0.1 ? '😔 Negative' : '😐 Neutral';
    const sarcCount = tweets.filter(t => t.is_sarcastic).length;

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">📊 Sentiment Gauge</span>
                <span style={{ fontSize: '0.65rem', fontFamily: 'JetBrains Mono, monospace', color: 'var(--text-muted)' }}>
                    {tweets.length} tweets
                </span>
            </div>
            <div className="card-body">
                <div className="gauge-outer">
                    <div className="gauge-big">{moodLabel}</div>
                    <div className="gauge-sub">
                        Avg score: <strong style={{ color: avgNumeric > 0 ? 'var(--pos)' : avgNumeric < 0 ? 'var(--neg)' : 'var(--neu)' }}>
                            {avgNumeric.toFixed(3)}
                        </strong>
                    </div>

                    <div className="gauge-bar-track" style={{ marginTop: '12px' }}>
                        <div className="gauge-seg gauge-seg-pos" style={{ width: `${posP}%` }} />
                        <div className="gauge-seg gauge-seg-neu" style={{ width: `${neuP}%` }} />
                        <div className="gauge-seg gauge-seg-neg" style={{ width: `${negP}%` }} />
                    </div>
                    <div className="gauge-labels">
                        <span style={{ color: 'var(--pos)' }}>▲ {posP}% Pos</span>
                        <span style={{ color: 'var(--neu)' }}>● {neuP}% Neu</span>
                        <span style={{ color: 'var(--neg)' }}>▼ {negP}% Neg</span>
                    </div>
                </div>

                <div className="stat-row" style={{ marginTop: '16px' }}>
                    <div className="stat-box">
                        <div className="stat-val" style={{ color: 'var(--pos)' }}>{pos}</div>
                        <div className="stat-lbl">Positive</div>
                    </div>
                    <div className="stat-box">
                        <div className="stat-val" style={{ color: 'var(--neg)' }}>{neg}</div>
                        <div className="stat-lbl">Negative</div>
                    </div>
                    <div className="stat-box">
                        <div className="stat-val" style={{ color: 'var(--neu)' }}>{neu}</div>
                        <div className="stat-lbl">Neutral</div>
                    </div>
                    <div className="stat-box">
                        <div className="stat-val" style={{ color: 'var(--joy)' }}>{sarcCount}</div>
                        <div className="stat-lbl">Sarcastic</div>
                    </div>
                </div>
            </div>
        </div>
    );
}
