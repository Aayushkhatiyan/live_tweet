"""
data/mock_stream.py
────────────────────
Offline tweet replay engine for hackathon demo / CI environments.

Curated dataset of 120 tweets spanning 6 topics with varied sentiment,
emotions, sarcasm, and fictional geo-metadata. Emitted at a configurable
rate into the same asyncio.Queue used by the live Twitter stream.
"""

from __future__ import annotations

import asyncio
import random
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator

from loguru import logger

# ── Curated Tweet Dataset ─────────────────────────────────────────────────────
# Each entry: (text, country_code, topic_tag)
_TWEET_POOL: list[tuple[str, str, str]] = [
    # ── Technology ────────────────────────────────────────────────────────────
    ("AI is going to change everything! Can't wait to see where we end up 🚀", "US", "AI"),
    ("I absolutely love how GPT-4 handles complex reasoning tasks. Mind-blowing stuff!", "GB", "AI"),
    ("Another day, another AI hype cycle. Wake me up when it actually works reliably.", "CA", "AI"),
    ("The new chip architectures from NVIDIA are wild. GPU prices still hurt though 😅", "IN", "AI"),
    ("Machine learning is the future — and the present. We're living in it.", "AU", "AI"),
    ("ChatGPT gave me completely wrong medical advice again. This tech is dangerous!", "DE", "AI"),
    ("Oh sure, AI will definitely save us all. Because what could go wrong? 🙄", "FR", "AI"),
    ("Deep learning models are getting so efficient. Running BERT on a phone now!", "JP", "AI"),
    ("I'm terrified of losing my job to automation. This isn't progress, it's chaos.", "BR", "AI"),
    ("Samsung's new chip announcement is incredible. The future is here.", "KR", "AI"),

    # ── Climate & Environment ────────────────────────────────────────────────
    ("Renewable energy adoption is accelerating faster than anyone predicted! 🌱", "US", "Climate"),
    ("The coral reefs are dying and nobody seems to care enough to do anything.", "AU", "Climate"),
    ("Wow, great, another record-breaking heatwave. So glad we tackled climate change 🙃", "GB", "Climate"),
    ("Solar panel costs have dropped 90% in a decade. This is genuinely hopeful!", "DE", "Climate"),
    ("Woke up to smoke-filled skies from wildfires. This is our new normal? Heartbreaking.", "CA", "Climate"),
    ("Ocean cleanup projects are showing real results. Humanity can fix this!", "NL", "Climate"),
    ("Another oil spill, another week of nothing changing. Devastated and angry.", "NG", "Climate"),
    ("Electric vehicles are finally becoming affordable for average families.", "CN", "Climate"),
    ("I trust corporations to protect the environment about as much as I trust a fox in a henhouse.", "FR", "Climate"),
    ("Climate summit produced real commitments this time. Cautiously optimistic 🌍", "SE", "Climate"),

    # ── Sports ───────────────────────────────────────────────────────────────
    ("GOAT performance last night! That comeback was unbelievable 🏆🔥", "US", "Sports"),
    ("My team lost again. Why do I even bother watching anymore. Absolutely gutted.", "GB", "Sports"),
    ("Yeah sure, 'fair play'. The refs were clearly biased. Total joke of a match.", "AR", "Sports"),
    ("The training sessions this squad puts in are incredible. Dedication pays off!", "NG", "Sports"),
    ("Olympics opening ceremony gave me chills. So proud to watch our athletes!", "JP", "Sports"),
    ("Disgusting scenes at the stadium today. Football hooliganism needs to end.", "DE", "Sports"),
    ("Oh wow another diving scandal in swimming. Surely nobody saw that coming 🙄", "AU", "Sports"),
    ("This new generation of athletes is truly special. Pure joy watching them compete.", "US", "Sports"),
    ("Lost a $200 sports bet. Today is cursed.", "CA", "Sports"),
    ("The World Cup bid going to our country is the best news I've heard all year!", "MX", "Sports"),

    # ── Economy & Finance ────────────────────────────────────────────────────
    ("Markets are up 3% today. My portfolio is finally recovering! 🎉", "US", "Economy"),
    ("Inflation is eating my savings alive. I can barely afford groceries.", "GB", "Economy"),
    ("Oh great, another bank bailout. But evictions for regular folks are fine right? 😤", "US", "Economy"),
    ("The startup ecosystem in India is booming. So many first-generation entrepreneurs!", "IN", "Economy"),
    ("Lost my job today due to company downsizing. Genuinely scared about the future.", "AU", "Economy"),
    ("Cryptocurrency might be volatile but the blockchain tech underneath is revolutionary.", "SG", "Economy"),
    ("Working three jobs and still can't make rent. The system is broken.", "US", "Economy"),
    ("New GDP numbers are fantastic. The economy is genuinely recovering!", "DE", "Economy"),
    ("Yeah the 'trickle-down' economics really worked out for everyone. Love it.", "GB", "Economy"),
    ("My small business survived the recession. Grateful to my amazing community 🙏", "CA", "Economy"),

    # ── Health & Wellness ────────────────────────────────────────────────────
    ("Finally got my health insurance sorted. Mental health coverage included! 😊", "US", "Health"),
    ("Hospital bill arrived for a 20-minute ER visit. $8,000. I want to cry.", "US", "Health"),
    ("Oh sure, just meditate and exercise to cure your depression. Super helpful.", "GB", "Health"),
    ("This new cancer immunotherapy trial results are genuinely exciting!", "DE", "Health"),
    ("My elderly mum just got back on her feet after surgery. So relieved and grateful.", "IN", "Health"),
    ("Mental health stigma is still rampant. People are suffering in silence.", "ZA", "Health"),
    ("Pharmaceutical companies raising insulin prices again. People will DIE.", "CA", "Health"),
    ("A new study shows that walking just 30 min/day dramatically reduces anxiety! 🚶", "AU", "Health"),
    ("Our underfunded healthcare workers deserve so much better than this.", "GB", "Health"),
    ("Telemedicine changed my life. Got specialist care I'd never have accessed before!", "NG", "Health"),

    # ── Entertainment & Pop Culture ────────────────────────────────────────────
    ("That season finale was the best thing I've ever watched. Standing ovation 👏", "US", "Entertainment"),
    ("The new Marvel movie was a CGI disaster. They've completely lost it.", "GB", "Entertainment"),
    ("Wow what a 'plot twist'. Only saw it coming from the very first scene. Genius writing 🙄", "AU", "Entertainment"),
    ("Taylor Swift's new album is pure emotion. I've been crying happy tears all day.", "US", "Entertainment"),
    ("K-dramas have officially consumed my entire soul and I have zero regrets 💜", "PH", "Entertainment"),
    ("The Grammy nominations are a JOKE. Underground artists carry the music industry.", "US", "Entertainment"),
    ("This new book series just destroyed me emotionally. Highly recommend!", "CA", "Entertainment"),
    ("Reality TV is rotting society's brain and I'm here for it. Don't judge me.", "GB", "Entertainment"),
    ("Best concert I've been to in years last night. Pure joy and energy ⚡", "BR", "Entertainment"),
    ("Oh great another superhero reboot. Original ideas are officially extinct.", "FR", "Entertainment"),

    # ── Mixed Sarcasm-heavy ──────────────────────────────────────────────────
    ("Love how my 'smart' home just locked me out. Technology is definitely making life easier.", "US", "Technology"),
    ("Oh fantastic, the app updated itself and now nothing works. 10/10 engineering.", "GB", "Technology"),
    ("My self-driving car tried to swerve into a bus today. So glad I opted for that feature!", "DE", "Technology"),
    ("Yes of course the social media algorithm shows me exactly what I want. Absolutely not a curated bubble.", "CA", "Technology"),
    ("Wonderful, my fitness tracker says I burned 50 calories. Meanwhile my pizza has 2000. So helpful.", "AU", "Technology"),

    # ── Positive emotion burst ───────────────────────────────────────────────
    ("Got accepted to my dream university!!! I can't stop smiling 😭🎉🎓", "IN", "Education"),
    ("My daughter took her first steps today. I am overwhelmed with so much love ❤️", "US", "Personal"),
    ("Just rescued a senior dog from the shelter. His first tail wag was everything 🐾", "CA", "Animals"),
    ("We won the community science fair! Three years of work finally paid off!", "GB", "Education"),
    ("Surprise! My best friend flew across the world to be at my wedding. I'm speechless.", "AU", "Personal"),

    # ── Negative emotion burst ──────────────────────────────────────────────
    ("The world feels so heavy right now. Sending love to everyone who's struggling tonight.", "US", "Personal"),
    ("We lost our house in the floods. Everything is gone. I don't know how to start again.", "PK", "Disaster"),
    ("Three years building that startup and it collapsed in a week. Devastated doesn't cover it.", "GB", "Economy"),
    ("The loneliness of this city is suffocating. Miss home more than words can express.", "DE", "Personal"),
    ("Watched someone get mugged and nobody helped. Lost my faith in people today.", "US", "Personal"),

    # ── Fear / Anticipation ─────────────────────────────────────────────────
    ("Waiting for my biopsy results. Hardest three days of my life.", "US", "Health"),
    ("Election results tomorrow. Genuinely terrified about what comes next.", "BR", "Politics"),
    ("Launch day in 12 hours. Every scenario running through my head. Can't sleep.", "IN", "Technology"),
    ("Starting chemotherapy next week. Scared but I have to fight this.", "AU", "Health"),
    ("First day at new job tomorrow. Excited and absolutely terrified.", "CA", "Personal"),

    # ── Trust / Optimism ────────────────────────────────────────────────────
    ("Our neighborhood started a community garden. This is what hope looks like. 🌻", "US", "Community"),
    ("Scientists just announced a breakthrough in Alzheimer's research. Don't give up.", "GB", "Health"),
    ("Teachers who change lives don't get nearly enough credit. Thank you Mrs. Sharma.", "IN", "Education"),
    ("Local volunteers rebuilt the playground in a single weekend. People are still good.", "CA", "Community"),
    ("Open source communities remind me every day that collaboration beats competition.", "DE", "Technology"),

    # ── Disgust / Anger ──────────────────────────────────────────────────────
    ("The corruption in this government is absolutely revolting. Enough is enough.", "NG", "Politics"),
    ("Food waste at this scale while millions starve is morally indefensible.", "US", "Social"),
    ("Child labor still exists in 2024 and we're arguing about irrelevant things. Disgusted.", "GB", "Social"),
    ("That CEO took a $50M bonus after laying off 5,000 workers. Nauseating.", "US", "Economy"),
    ("Animal cruelty videos on the internet. Reported, but still furious it exists.", "AU", "Social"),

    # ── Surprise ────────────────────────────────────────────────────────────
    ("Wait WHAT — they just announced free university for everyone?! Is this real??", "DE", "Education"),
    ("My 80-year-old grandma just went viral on TikTok. Did NOT see that coming!", "US", "Entertainment"),
    ("Completely unexpected plot twist in the economy: inflation actually dropped to 2%!", "GB", "Economy"),
    ("The scientific paper results just reversed everything we thought about sleep. Wow.", "US", "Science"),
    ("Our city mayor just announced a full public transport overhaul starting next month. Shocked!", "NL", "Infrastructure"),

    # ── Nuanced / Mixed ─────────────────────────────────────────────────────
    ("I love my job but the burnout is real. Is this what success is supposed to feel like?", "US", "Personal"),
    ("Renewable energy is great but the job displacement in coal communities is a real crisis.", "AU", "Climate"),
    ("Social media connects me to people I love but destroys my mental health. The trade-off is brutal.", "GB", "Technology"),
    ("The diversity numbers at big tech are improving but the inclusion culture still needs work.", "US", "Technology"),
    ("Proud of how far we've come on LGBTQ+ rights but watching what's happening in some countries breaks my heart.", "CA", "Social"),
]


async def mock_stream(
    queue: asyncio.Queue,
    delay_ms: int = 800,
) -> None:
    """
    Continuously emit synthetic tweet events from the curated pool.
    Shuffles the pool each epoch for variety.

    Args:
        queue:    Target asyncio.Queue (shared with the API broadcaster)
        delay_ms: Milliseconds between emissions
    """
    logger.info("🎭 Mock stream active — replaying curated dataset ({}  tweets)", len(_TWEET_POOL))
    pool = list(_TWEET_POOL)

    while True:
        random.shuffle(pool)
        for text, country, topic in pool:
            tweet_obj = {
                "id": str(uuid.uuid4()),
                "text": text,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "country_code": country,
                "topic": topic,
                "source": "mock",
            }
            await queue.put(tweet_obj)
            await asyncio.sleep(delay_ms / 1000.0)


async def generate_tweets(count: int = 20) -> AsyncGenerator[dict, None]:
    """One-shot generator for testing — yields `count` mock tweets."""
    pool = list(_TWEET_POOL)
    random.shuffle(pool)
    for text, country, topic in pool[:count]:
        yield {
            "id": str(uuid.uuid4()),
            "text": text,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "country_code": country,
            "topic": topic,
            "source": "mock",
        }
