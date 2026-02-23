import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
    title: 'SIC Live Tweet Sentiment Analysis | Samsung Innovation Campus',
    description:
        'Real-time multi-dimensional social media sentiment intelligence — 8-class emotion analysis, sarcasm detection, geolocation heatmap, and temporal drift alerting.',
    keywords: ['sentiment analysis', 'NLP', 'machine learning', 'Twitter', 'Samsung Innovation Campus'],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="en">
            <head>
                <link rel="preconnect" href="https://fonts.googleapis.com" />
                <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
            </head>
            <body>{children}</body>
        </html>
    );
}
