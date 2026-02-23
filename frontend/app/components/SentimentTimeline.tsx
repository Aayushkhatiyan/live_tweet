'use client';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
    ReferenceLine, ResponsiveContainer, Legend,
} from 'recharts';

interface TimelinePoint {
    timestamp: string;
    avg_sentiment: number;
    positive_pct: number;
    negative_pct: number;
    neutral_pct: number;
    tweet_count: number;
}

interface Props { data: TimelinePoint[] }

const CustomTooltip = ({ active, payload, label }: any) => {
    if (!active || !payload?.length) return null;
    const d = payload[0]?.payload as TimelinePoint;
    return (
        <div style={{
            background: 'rgba(13,24,41,0.97)', border: '1px solid rgba(59,130,246,0.3)',
            borderRadius: '10px', padding: '10px 14px', fontSize: '0.72rem', color: '#f0f6ff',
        }}>
            <p style={{ color: 'var(--text-muted)', marginBottom: 6 }}>{label}</p>
            <p>Avg sentiment: <strong style={{ color: d?.avg_sentiment >= 0 ? 'var(--pos)' : 'var(--neg)' }}>
                {d?.avg_sentiment?.toFixed(3)}
            </strong></p>
            <p style={{ color: 'var(--pos)' }}>Positive: {d?.positive_pct?.toFixed(1)}%</p>
            <p style={{ color: 'var(--neg)' }}>Negative: {d?.negative_pct?.toFixed(1)}%</p>
            <p style={{ color: 'var(--neu)' }}>Neutral: {d?.neutral_pct?.toFixed(1)}%</p>
            <p style={{ color: 'var(--text-muted)' }}>Tweets: {d?.tweet_count}</p>
        </div>
    );
};

export default function SentimentTimeline({ data }: Props) {
    const formatted = data.map(d => ({
        ...d,
        time: new Date(d.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    }));

    return (
        <div className="card span-2">
            <div className="card-header">
                <span className="card-title">📈 Sentiment Timeline</span>
                <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>
                    Rolling 60-point window
                </span>
            </div>
            <div className="card-body" style={{ padding: '8px 12px 16px' }}>
                {formatted.length < 2 ? (
                    <div style={{ textAlign: 'center', padding: '50px', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                        Building timeline data…
                    </div>
                ) : (
                    <ResponsiveContainer width="100%" height={220}>
                        <AreaChart data={formatted} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                            <defs>
                                <linearGradient id="posGrad" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
                                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                                </linearGradient>
                                <linearGradient id="negGrad" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.25} />
                                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                                </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(59,130,246,0.08)" />
                            <XAxis dataKey="time" tick={{ fill: '#4a6380', fontSize: 10 }} tickLine={false} />
                            <YAxis domain={[0, 100]} tick={{ fill: '#4a6380', fontSize: 10 }} tickLine={false} unit="%" />
                            <Tooltip content={<CustomTooltip />} />
                            <ReferenceLine y={50} stroke="rgba(107,114,128,0.3)" strokeDasharray="4 4" />
                            <Area
                                type="monotone" dataKey="positive_pct" name="Positive"
                                stroke="#10b981" fill="url(#posGrad)" strokeWidth={2}
                            />
                            <Area
                                type="monotone" dataKey="negative_pct" name="Negative"
                                stroke="#ef4444" fill="url(#negGrad)" strokeWidth={2}
                            />
                            <Legend
                                wrapperStyle={{ fontSize: '0.72rem', color: 'var(--text-secondary)', paddingTop: '8px' }}
                            />
                        </AreaChart>
                    </ResponsiveContainer>
                )}
            </div>
        </div>
    );
}
