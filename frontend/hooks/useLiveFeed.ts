/**
 * hooks/useLiveFeed.ts
 * Manages the WebSocket connection to the backend stream.
 * Reconnects automatically on disconnect.
 * Returns the enriched tweet stream, alerts, and connection status.
 */
'use client';

import { useEffect, useRef, useState, useCallback } from 'react';

export interface EmotionScores {
    joy: number; trust: number; fear: number; surprise: number;
    sadness: number; disgust: number; anger: number; anticipation: number;
}

export interface EnrichedTweet {
    id: string;
    raw_text: string;
    clean_text: string | null;
    created_at: string | null;
    country_code: string | null;
    topic: string | null;
    source: string;
    vader_label: string;
    vader_score: number;
    vader_compound: number;
    bert_label: string;
    bert_score: number;
    dominant_emotion: string;
    emotion_scores: EmotionScores;
    is_sarcastic: boolean;
    sarcasm_score: number;
    final_sentiment: 'positive' | 'negative' | 'neutral';
    final_confidence: number;
    sentiment_numeric: number;
    inference_ms: number;
}

export interface DriftAlert {
    timestamp: string;
    z_score: number;
    direction: string;
    mean_before: number;
    mean_after: number;
    message: string;
}

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
const MAX_TWEETS = 60;
const MAX_ALERTS = 10;

export function useLiveFeed() {
    const [tweets, setTweets] = useState<EnrichedTweet[]>([]);
    const [alerts, setAlerts] = useState<DriftAlert[]>([]);
    const [connected, setConnected] = useState(false);
    const [totalCount, setTotalCount] = useState(0);
    const wsRef = useRef<WebSocket | null>(null);
    const retryRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) return;

        const ws = new WebSocket(`${WS_URL}/ws/live`);
        wsRef.current = ws;

        ws.onopen = () => {
            setConnected(true);
            if (retryRef.current) clearTimeout(retryRef.current);
        };

        ws.onmessage = (event) => {
            // uvicorn sends binary (Blob in browser, Buffer in Node)
            // We need to decode it before parsing
            const handleText = (text: string) => {
                try {
                    const msg = JSON.parse(text) as { type: string; data: unknown };
                    if (msg.type === 'tweet') {
                        const t = msg.data as EnrichedTweet;
                        setTweets((prev) => [t, ...prev].slice(0, MAX_TWEETS));
                        setTotalCount((n) => n + 1);
                    } else if (msg.type === 'alert') {
                        const a = msg.data as DriftAlert;
                        setAlerts((prev) => [a, ...prev].slice(0, MAX_ALERTS));
                    }
                    // ignore 'ping' type
                } catch (_) { /* ignore malformed JSON */ }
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

    return { tweets, alerts, connected, totalCount };
}
