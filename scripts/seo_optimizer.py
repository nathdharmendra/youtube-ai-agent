#!/usr/bin/env python3
import argparse
import os
import sys
import re
import json
from pathlib import Path
from typing import List, Dict, Optional
from collections import Counter

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    requests = None
    BeautifulSoup = None

try:
    from rake_nltk import Rake
    import nltk
    nltk.download("stopwords", quiet=True)
    nltk.download("punkt", quiet=True)
except ImportError:
    Rake = None

sys.path.insert(0, str(Path(__file__).parent.parent / "config"))
import yaml


def load_settings():
    settings_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


SETTINGS = load_settings()
SEO_CONFIG = SETTINGS.get("seo", {})

TITLE_MAX = SEO_CONFIG.get("title_max_length", 100)
DESC_MAX = SEO_CONFIG.get("description_max_length", 5000)
TAGS_MAX = SEO_CONFIG.get("tags_max_count", 15)
HASHTAGS_MAX = SEO_CONFIG.get("hashtags_max_count", 3)
DEFAULT_HASHTAGS = SEO_CONFIG.get("default_hashtags", ["shorts", "viral", "trending"])


COMMON_KEYWORDS = {
    "gaming": ["gameplay", "walkthrough", "tips", "tricks", "guide", "review", "let's play", "best", "top 10", "secrets", "easter eggs", "speedrun", "mods", "update", "patch notes"],
    "tech": ["review", "unboxing", "setup", "tutorial", "how to", "best", "vs", "comparison", "specs", "performance", "benchmark", "budget", "premium", "2024", "new"],
    "education": ["explained", "tutorial", "learn", "course", "lesson", "beginner", "advanced", "tips", "mistakes", "how to", "guide", "masterclass", "certification", "career"],
    "lifestyle": ["vlog", "routine", "day in life", "tips", "hacks", "organization", "minimalism", "productivity", "morning", "evening", "weekly", "monthly", "favorites", "essentials"],
    "finance": ["investing", "stocks", "crypto", "passive income", "budgeting", "saving", "financial freedom", "side hustle", "make money", "wealth", "portfolio", "dividends", "etf", "real estate"],
    "fitness": ["workout", "exercise", "gym", "home workout", "muscle", "fat loss", "weight loss", "nutrition", "diet", "protein", "supplements", "transformation", "motivation", "routine"],
    "cooking": ["recipe", "easy", "quick", "healthy", "meal prep", "dinner", "breakfast", "dessert", "baking", "vegan", "keto", "budget", "ingredients", "technique", "restaurant style"],
    "travel": ["guide", "tips", "budget", "itinerary", "hidden gems", "best time", "what to do", "where to eat", "accommodation", "transport", "solo", "family", "backpacking", "luxury"],
}


def extract_keywords_rake(text: str, max_keywords: int = 20) -> List[str]:
    if not Rake:
        return []
    r = Rake(min_length=1, max_length=3)
    r.extract_keywords_from_text(text)
    return r.get_ranked_phrases()[:max_keywords]


def extract_keywords_simple(text: str, max_keywords: int = 20) -> List[str]:
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    stopwords = {"the", "and", "for", "are", "but", "not", "you", "all", "can", "had", "her", "was", "one", "our", "out", "day", "get", "has", "him", "his", "how", "its", "may", "new", "now", "old", "see", "two", "way", "who", "boy", "did", "man", "men", "put", "say", "she", "too", "use", "what", "when", "which", "will", "with", "your"}
    filtered = [w for w in words if w not in stopwords and len(w) > 2]
    return [kw for kw, _ in Counter(filtered).most_common(max_keywords)]


def get_topic_keywords(topic: str) -> List[str]:
    topic = topic.lower()
    for key, keywords in COMMON_KEYWORDS.items():
        if key in topic or topic in key:
            return keywords
    return []


def generate_title_options(
    main_topic: str,
    keywords: List[str],
    style: str = "clickworthy",
    max_length: int = TITLE_MAX,
) -> List[str]:
    templates = {
        "clickworthy": [
            f"{main_topic}: {keywords[0].title()} You Need to Know!",
            f"Stop Doing This in {main_topic}! {keywords[0].title()} Explained",
            f"I Tried {keywords[0].title()} for {main_topic} - Results Shocked Me",
            f"The Truth About {main_topic}: {keywords[0].title()} Revealed",
            f"{main_topic} {keywords[0].title()} - Complete Guide 2024",
        ],
        "educational": [
            f"How to {keywords[0]} in {main_topic}: Step by Step Guide",
            f"{main_topic} Tutorial: Master {keywords[0].title()} Today",
            f"Learn {main_topic}: {keywords[0].title()} for Beginners",
            f"{keywords[0].title()} in {main_topic} Explained Simply",
            f"Master {main_topic}: {keywords[0].title()} Techniques",
        ],
        "listicle": [
            f"Top {min(10, len(keywords))} {keywords[0].title()} Tips for {main_topic}",
            f"{len(keywords)} {main_topic} {keywords[0].title()} Secrets You Missed",
            f"Best {keywords[0].title()} for {main_topic} in 2024",
            f"{main_topic}: {len(keywords)} Things You Must Know About {keywords[0].title()}",
        ],
        "question": [
            f"What is {keywords[0].title()} in {main_topic}?",
            f"How Does {keywords[0].title()} Work in {main_topic}?",
            f"Is {keywords[0].title()} Worth It for {main_topic}?",
            f"Why {keywords[0].title()} Matters for {main_topic}?",
        ],
        "short": [
            f"{main_topic}: {keywords[0].title()} #{keywords[1] if len(keywords) > 1 else ''}",
            f"{keywords[0].title()} {main_topic} Tips #{keywords[1] if len(keywords) > 1 else ''}",
            f"Quick {main_topic} {keywords[0].title()} #{keywords[1] if len(keywords) > 1 else ''}",
        ],
    }

    options = templates.get(style, templates["clickworthy"])
    return [t[:max_length] for t in options if len(t) <= max_length]


def generate_description(
    title: str,
    topic: str,
    keywords: List[str],
    include_timestamps: bool = False,
    include_links: bool = True,
) -> str:
    sections = []

    sections.append(f"In this video, we cover {topic.lower()} with focus on {', '.join(keywords[:3])}.")
    sections.append("")

    sections.append("📋 WHAT YOU'LL LEARN:")
    for i, kw in enumerate(keywords[:5], 1):
        sections.append(f"  {i}. {kw.title()}")
    sections.append("")

    if include_timestamps:
        sections.append("⏱️ TIMESTAMPS:")
        sections.append("  0:00 - Introduction")
        for i, kw in enumerate(keywords[:5], 1):
            sections.append(f"  {i}:00 - {kw.title()}")
        sections.append(f"  {len(keywords[:5])+1}:00 - Conclusion")
        sections.append("")

    sections.append("🔗 CONNECT WITH ME:")
    sections.append("  Subscribe: https://youtube.com/@yourchannel")
    sections.append("  Instagram: https://instagram.com/yourhandle")
    sections.append("  Twitter: https://twitter.com/yourhandle")
    sections.append("")

    hashtags = " ".join(f"#{kw.replace(' ', '')}" for kw in keywords[:HASHTAGS_MAX])
    sections.append(hashtags)

    desc = "\n".join(sections)
    return desc[:DESC_MAX]


def generate_tags(
    topic: str,
    keywords: List[str],
    topic_keywords: List[str],
    max_tags: int = TAGS_MAX,
) -> List[str]:
    all_tags = []

    all_tags.append(topic)
    all_tags.extend(keywords[:5])
    all_tags.extend(topic_keywords[:5])

    variations = []
    for kw in keywords[:3]:
        variations.append(kw.replace(" ", ""))
        variations.append(kw.replace(" ", "-"))
    all_tags.extend(variations)

    seen = set()
    unique_tags = []
    for tag in all_tags:
        tag_lower = tag.lower().strip()
        if tag_lower and tag_lower not in seen and len(tag) <= 50:
            seen.add(tag_lower)
            unique_tags.append(tag)

    return unique_tags[:max_tags]


def analyze_title(title: str) -> Dict:
    analysis = {
        "length": len(title),
        "optimal_length": 60 <= len(title) <= 100,
        "has_numbers": bool(re.search(r"\d+", title)),
        "has_brackets": bool(re.search(r"[\[\]\(\)]", title)),
        "has_colon": ":" in title,
        "has_question": "?" in title,
        "has_exclamation": "!" in title,
        "capitalization": "Title Case" if title.istitle() else "Other",
        "keywords_found": [],
        "score": 0,
    }

    score = 0
    if analysis["optimal_length"]:
        score += 20
    if analysis["has_numbers"]:
        score += 15
    if analysis["has_brackets"]:
        score += 10
    if analysis["has_colon"]:
        score += 10
    if analysis["has_question"]:
        score += 10
    if analysis["has_exclamation"]:
        score += 5
    if analysis["capitalization"] == "Title Case":
        score += 10

    analysis["score"] = min(score, 100)
    return analysis


def fetch_trending_keywords(topic: str) -> List[str]:
    if not requests or not BeautifulSoup:
        return []

    try:
        url = f"https://www.youtube.com/results?search_query={topic}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")

        scripts = soup.find_all("script")
        keywords = []
        for script in scripts:
            if "var ytInitialData" in script.text:
                content = script.text
                matches = re.findall(r'"searchQuery":"([^"]+)"', content)
                keywords.extend(matches)
                break

        return list(set(keywords))[:10]
    except Exception:
        return []


def main():
    parser = argparse.ArgumentParser(description="YouTube SEO Optimizer")
    parser.add_argument("--title", help="Existing title to analyze")
    parser.add_argument("--topic", required=True, help="Main topic/keyword")
    parser.add_argument("--description", help="Existing description to analyze")
    parser.add_argument("--keywords", help="Comma-seeded keywords")
    parser.add_argument("--style", choices=["clickworthy", "educational", "listicle", "question", "short"], default="clickworthy")
    parser.add_argument("--language", default="en", help="Content language")
    parser.add_argument("--fetch-trending", action="store_true", help="Fetch trending keywords from YouTube")
    parser.add_argument("--output", help="Output JSON file")

    args = parser.parse_args()

    user_keywords = [k.strip() for k in args.keywords.split(",")] if args.keywords else []
    topic_keywords = get_topic_keywords(args.topic)
    all_keywords = user_keywords + topic_keywords

    if args.fetch_trending:
        trending = fetch_trending_keywords(args.topic)
        all_keywords = trending + all_keywords

    seen = set()
    unique_keywords = []
    for kw in all_keywords:
        kl = kw.lower()
        if kl not in seen:
            seen.add(kl)
            unique_keywords.append(kw)

    result = {
        "topic": args.topic,
        "keywords": unique_keywords[:20],
        "topic_keywords": topic_keywords,
        "title_suggestions": generate_title_options(args.topic, unique_keywords, args.style),
        "description_template": generate_description(args.topic, args.topic, unique_keywords),
        "tags": generate_tags(args.topic, unique_keywords, topic_keywords),
        "hashtags": [f"#{kw.replace(' ', '')}" for kw in unique_keywords[:HASHTAGS_MAX]],
        "default_hashtags": DEFAULT_HASHTAGS,
    }

    if args.title:
        result["title_analysis"] = analyze_title(args.title)

    if args.output:
        with open(args.output, "w") as f:
            json.dump(result, f, indent=2)
        print(f"Results saved to {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()