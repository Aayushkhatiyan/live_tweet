'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import dynamic from 'next/dynamic';

const LiveFeed = dynamic(() => import('./components/LiveFeed'), { ssr: false });
const SentimentGauge = dynamic(() => import('./components/SentimentGauge'), { ssr: false });
const EmotionRadar = dynamic(() => import('./components/EmotionRadar'), { ssr: false });
const SentimentTimeline = dynamic(() => import('./components/SentimentTimeline'), { ssr: false });
const TopicCloud = dynamic(() => import('./components/TopicCloud'), { ssr: false });
const GeoHeatmap = dynamic(() => import('./components/GeoHeatmap'), { ssr: false });
const AlertBanner = dynamic(() => import('./components/AlertBanner'), { ssr: false });
const InjectPanel = dynamic(() => import('./components/InjectPanel'), { ssr: false });

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const MAX_TWEETS = 60;
const MAX_ALERTS = 10;

// Match the shape AlertBanner imports from useLiveFeed
interface DriftAlert {
    timestamp: string; z_score: number;
    direction: string; message: string;
    mean_before: number; mean_after: number;
}

// Shape used by SentimentGauge & EmotionRadar (EnrichedTweet)
interface EnrichedTweet {
    id: string; raw_text: string;
    final_sentiment: string; final_confidence: number;
    dominant_emotion: string; emotion_scores: Record<string, number>;
    is_sarcastic: boolean; sarcasm_score: number;
    country_code?: string; vader_compound: number;
    sentiment_numeric: number; source?: string;
}

interface TimelinePoint {
    timestamp: string; avg_sentiment: number;
    positive_pct: number; negative_pct: number;
    neutral_pct: number; tweet_count: number;
}

export default function Dashboard() {
    const [tweets, setTweets] = useState<EnrichedTweet[]>([]);
    const [alerts, setAlerts] = useState<DriftAlert[]>([]);
    const [totalCount, setTotal] = useState(0);
    const [connected, setConnected] = useState(false);
    const [timeline, setTimeline] = useState<TimelinePoint[]>([]);
    const wsRef = useRef<WebSocket | null>(null);
    const retryRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    // ── WebSocket ─────────────────────────────────────────────────────
    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) return;
        const ws = new WebSocket(`${WS_URL}/ws/live`);
        wsRef.current = ws;

        ws.onopen = () => {
            setConnected(true);
            if (retryRef.current) clearTimeout(retryRef.current);
        };

        ws.onmessage = (event) => {
            const handleText = (text: string) => {
                try {
                    const msg = JSON.parse(text) as { type: string; data: unknown };
                    if (msg.type === 'tweet') {
                        const t = msg.data as EnrichedTweet;
                        setTweets(prev => [t, ...prev].slice(0, MAX_TWEETS));
                        setTotal(n => n + 1);
                    } else if (msg.type === 'alert') {
                        const a = msg.data as DriftAlert;
                        setAlerts(prev => [a, ...prev].slice(0, MAX_ALERTS));
                    }
                } catch (_) { }
            };

            if (typeof event.data === 'string') {
                handleText(event.data);
            } else if (event.data instanceof Blob) {
                event.data.text().then(handleText).catch(() => { });
            } else if (event.data instanceof ArrayBuffer) {
                handleText(new TextDecoder().decode(event.data));
            }
        };

        ws.onerror = () => setConnected(false);
        ws.onclose = () => {
            setConnected(false);
            retryRef.current = setTimeout(connect, 3000);
        };
    }, []);

    useEffect(() => {
        connect();
        return () => {
            wsRef.current?.close();
            if (retryRef.current) clearTimeout(retryRef.current);
        };
    }, [connect]);

    // ── Poll timeline ─────────────────────────────────────────────────
    useEffect(() => {
        const poll = async () => {
            try {
                const res = await fetch(`${API_URL}/analytics/timeline?limit=60`);
                if (res.ok) {
                    const json = await res.json();
                    setTimeline(json.points || json || []);
                }
            } catch (_) { }
        };
        poll();
        const id = setInterval(poll, 5000);
        return () => clearInterval(id);
    }, []);

    return (
        <>
            {/* ── Header ────────────────────────────────────────────────── */}
            <header className="header">
                <div className="header-logo">
                    <div className="header-logo-icon">📡</div>
                    <div>
                        <div className="header-title">SIC Live Sentiment Analysis</div>
                        <div className="header-subtitle">Samsung Innovation Campus · Real-time Intelligence</div>
                    </div>
                </div>
                <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                    <div className="live-badge">
                        <div className="live-dot" />
                        Live
                    </div>
                    <div style={{
                        fontSize: '0.65rem', fontFamily: 'monospace', color: '#4a6380',
                        background: 'rgba(59,130,246,0.06)', border: '1px solid rgba(59,130,246,0.15)',
                        borderRadius: 8, padding: '4px 10px',
                    }}>
                        {totalCount.toLocaleString()} tweets
                    </div>
                </div>
            </header>

            {/* ── Main grid ─────────────────────────────────────────────── */}
            <main className="dashboard">

                {/* Col 1: Live feed — tall, spans 2 rows */}
                <div className="card" style={{ gridRow: 'span 2', display: 'flex', flexDirection: 'column', minHeight: 560 }}>
                    <div className="card-header">
                        <span className="card-title">🐦 Live Tweet Feed</span>
                        <span style={{ fontSize: '0.65rem', fontFamily: 'monospace', color: '#4a6380' }}>
                            {tweets.length} shown
                        </span>
                    </div>
                    <div style={{ flex: 1, overflow: 'hidden' }}>
                        <LiveFeed tweets={tweets} totalCount={totalCount} connected={connected} />
                    </div>
                </div>

                {/* Col 2: Sentiment Gauge (renders its own card) */}
                <SentimentGauge tweets={tweets} />

                {/* Col 3: Emotion Radar (renders its own card) */}
                <EmotionRadar tweets={tweets} />

                {/* Row 2, col 2-3: Alert Banner */}
                <AlertBanner alerts={alerts} />

                {/* Row 3: Timeline — renders its own card (span-2 internally, override to span-3) */}
                <div style={{ gridColumn: 'span 3' }}>
                    <SentimentTimeline data={timeline} />
                </div>

                {/* Row 4 col 1: Topics (self-fetching, no props) */}
                <TopicCloud />

                {/* Row 4 col 2-3: Geo map (self-fetching, no props) */}
                <GeoHeatmap />

                {/* Row 5 full width: Inject panel */}
                <div className="card span-3">
                    <div className="card-header">
                        <span className="card-title">🧪 Inject Tweet into Pipeline</span>
                        <span style={{ fontSize: '0.6rem', color: '#4a6380' }}>Result appears in Live Feed above ↑</span>
                    </div>
                    <div className="card-body">
                        <InjectPanel />
                    </div>
                </div>

            </main>

            <footer className="footer">
                SIC Live Sentiment Analysis ·&nbsp;
                Samsung Innovation Campus Hackathon ·&nbsp;
                VADER + DistilBERT + RoBERTa + Sarcasm Detector
            </footer>
        </>
    );
}
