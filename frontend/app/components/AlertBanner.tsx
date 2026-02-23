'use client';
import type { DriftAlert } from '@/hooks/useLiveFeed';

interface Props { alerts: DriftAlert[] }

const DIRECTION_LABELS: Record<string, { icon: string; label: string; color: string }> = {
    positive_shift: { icon: '📈', label: 'Positive Surge', color: 'var(--pos)' },
    negative_shift: { icon: '📉', label: 'Negative Drop', color: 'var(--neg)' },
};

export default function AlertBanner({ alerts }: Props) {
    if (alerts.length === 0) {
        return (
            <div className="card">
                <div className="card-header">
                    <span className="card-title">⚡ Drift Alerts</span>
                </div>
                <div className="card-body" style={{ textAlign: 'center', padding: '28px', color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                    No anomalies detected. Sentiment is stable.
                </div>
            </div>
        );
    }

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">⚡ Drift Alerts</span>
                <span style={{
                    background: 'rgba(239,68,68,0.12)', color: 'var(--neg)',
                    border: '1px solid rgba(239,68,68,0.3)',
                    borderRadius: '100px', padding: '2px 8px', fontSize: '0.65rem', fontWeight: 700,
                }}>
                    {alerts.length} NEW
                </span>
            </div>
            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {alerts.map((a, i) => {
                    const dir = DIRECTION_LABELS[a.direction] || { icon: '⚠️', label: 'Shift', color: 'var(--joy)' };
                    return (
                        <div key={i} className="alert-banner">
                            <span className="alert-icon">{dir.icon}</span>
                            <div style={{ flex: 1 }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                                    <span style={{ fontSize: '0.72rem', fontWeight: 700, color: dir.color }}>{dir.label}</span>
                                    <span style={{
                                        fontSize: '0.62rem', background: 'rgba(239,68,68,0.1)',
                                        color: 'var(--neg)', padding: '1px 6px', borderRadius: '4px',
                                        fontFamily: 'JetBrains Mono, monospace',
                                    }}>
                                        z={a.z_score.toFixed(2)}
                                    </span>
                                </div>
                                <p className="alert-text">{a.message}</p>
                                <p className="alert-time">{new Date(a.timestamp).toLocaleTimeString()}</p>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
