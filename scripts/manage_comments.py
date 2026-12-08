#!/usr/bin/env python3
import argparse
import os
import sys
import re
import time
import random
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent))
from auth import get_youtube_service, get_channel_config
import yaml


def load_settings():
    settings_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


SETTINGS = load_settings()
COMMENT_CONFIG = SETTINGS.get("comments", {})

REPLY_TEMPLATES = COMMENT_CONFIG.get("reply_templates", [
    "Thanks for watching! 🙏",
    "Glad you liked it! 😊",
    "Subscribe for more! 🔔",
])
SPAM_KEYWORDS = COMMENT_CONFIG.get("spam_keywords", [
    "subscribe to my channel",
    "check out my video",
    "http://",
    "https://",
    "www.",
    "bit.ly",
    "t.me",
    "discord.gg",
])
MAX_REPLIES = COMMENT_CONFIG.get("max_replies_per_video", 50)
REPLY_DELAY = COMMENT_CONFIG.get("reply_delay_range", [5, 30])


def is_spam(comment_text: str) -> bool:
    text_lower = comment_text.lower()
    return any(keyword in text_lower for keyword in SPAM_KEYWORDS)


def get_comments(
    youtube,
    video_id: str,
    max_results: int = 100,
    order: str = "time",
    page_token: Optional[str] = None,
) -> Dict:
    request = youtube.commentThreads().list(
        part="snippet,replies",
        videoId=video_id,
        maxResults=max_results,
        order=order,
        pageToken=page_token,
        textFormat="plainText",
    )
    return request.execute()


def get_comment_replies(youtube, parent_id: str, max_results: int = 50) -> List[Dict]:
    request = youtube.comments().list(
        part="snippet",
        parentId=parent_id,
        maxResults=max_results,
        textFormat="plainText",
    )
    return request.execute().get("items", [])


def reply_to_comment(youtube, parent_id: str, text: str) -> Dict:
    request = youtube.comments().insert(
        part="snippet",
        body={
            "snippet": {
                "parentId": parent_id,
                "textOriginal": text,
            }
        },
    )
    return request.execute()


def heart_comment(youtube, comment_id: str) -> Dict:
    request = youtube.comments().setModerationStatus(
        id=comment_id,
        moderationStatus="published",
    )
    return request.execute()


def delete_comment(youtube, comment_id: str) -> Dict:
    request = youtube.comments().delete(id=comment_id)
    return request.execute()


def hold_for_review(youtube, comment_id: str) -> Dict:
    request = youtube.comments().setModerationStatus(
        id=comment_id,
        moderationStatus="heldForReview",
    )
    return request.execute()


def process_comments(
    video_id: str,
    channel: Optional[str] = None,
    auto_reply: bool = False,
    filter_spam: bool = False,
    heart_best: bool = False,
    max_replies: int = MAX_REPLIES,
    reply_templates: Optional[List[str]] = None,
    dry_run: bool = False,
) -> Dict:
    youtube = get_youtube_service(channel)
    channel_config = get_channel_config(channel)

    templates = reply_templates or REPLY_TEMPLATES
    stats = {
        "total": 0,
        "replied": 0,
        "spam_filtered": 0,
        "hearted": 0,
        "errors": 0,
    }

    page_token = None
    while stats["replied"] < max_replies:
        response = get_comments(youtube, video_id, max_results=100, page_token=page_token)
        items = response.get("items", [])

        if not items:
            break

        for item in items:
            if stats["replied"] >= max_replies:
                break

            stats["total"] += 1
            top_comment = item["snippet"]["topLevelComment"]["snippet"]
            comment_id = item["snippet"]["topLevelComment"]["id"]
            comment_text = top_comment["textDisplay"]
            author = top_comment["authorDisplayName"]
            like_count = top_comment.get("likeCount", 0)
            has_replies = item["snippet"]["totalReplyCount"] > 0

            author_channel_id = top_comment.get("authorChannelId", {}).get("value")
            channel_id = getattr(youtube, "_channel_id", None)

            if author_channel_id == channel_id:
                continue

            if has_replies:
                replies = get_comment_replies(youtube, comment_id)
                already_replied = any(
                    r["snippet"].get("authorChannelId", {}).get("value") == channel_id
                    for r in replies
                )
                if already_replied:
                    continue

            if filter_spam and is_spam(comment_text):
                if not dry_run:
                    try:
                        hold_for_review(youtube, comment_id)
                        stats["spam_filtered"] += 1
                        print(f"  Held for review (spam): {author} - {comment_text[:50]}...")
                    except Exception as e:
                        print(f"  Error holding comment: {e}")
                        stats["errors"] += 1
                continue

            if heart_best and like_count > 10 and not has_replies:
                if not dry_run:
                    try:
                        heart_comment(youtube, comment_id)
                        stats["hearted"] += 1
                        print(f"  Hearted: {author} ({like_count} likes)")
                    except Exception as e:
                        print(f"  Error hearting: {e}")
                        stats["errors"] += 1

            if auto_reply and not has_replies and like_count >= 0:
                reply_text = random.choice(templates)
                if not dry_run:
                    try:
                        reply_to_comment(youtube, comment_id, reply_text)
                        stats["replied"] += 1
                        print(f"  Replied to {author}: {reply_text}")
                        time.sleep(random.uniform(REPLY_DELAY[0], REPLY_DELAY[1]))
                    except Exception as e:
                        print(f"  Error replying: {e}")
                        stats["errors"] += 1
                else:
                    print(f"  [DRY RUN] Would reply to {author}: {reply_text}")
                    stats["replied"] += 1

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return stats


def main():
    parser = argparse.ArgumentParser(description="Manage YouTube Comments")
    parser.add_argument("--video-id", required=True, help="Video ID to process")
    parser.add_argument("--channel", help="Channel name from config")
    parser.add_argument("--auto-reply", action="store_true", help="Auto-reply to comments")
    parser.add_argument("--filter-spam", action="store_true", help="Filter spam comments")
    parser.add_argument("--heart-best", action="store_true", help="Heart high-engagement comments")
    parser.add_argument("--max-replies", type=int, default=MAX_REPLIES, help="Max replies per run")
    parser.add_argument("--reply-templates", help="Comma-separated reply templates")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without executing")
    parser.add_argument("--list-only", action="store_true", help="Just list comments")

    args = parser.parse_args()

    if args.list_only:
        youtube = get_youtube_service(args.channel)
        response = get_comments(youtube, args.video_id, max_results=50)
        for item in response.get("items", []):
            c = item["snippet"]["topLevelComment"]["snippet"]
            print(f"{c['authorDisplayName']}: {c['textDisplay'][:80]}... ({c.get('likeCount', 0)} likes)")
        return

    templates = None
    if args.reply_templates:
        templates = [t.strip() for t in args.reply_templates.split(",")]

    print(f"Processing comments for video: {args.video_id}")
    if args.dry_run:
        print("DRY RUN MODE - No changes will be made")

    stats = process_comments(
        video_id=args.video_id,
        channel=args.channel,
        auto_reply=args.auto_reply,
        filter_spam=args.filter_spam,
        heart_best=args.heart_best,
        max_replies=args.max_replies,
        reply_templates=templates,
        dry_run=args.dry_run,
    )

    print("\n--- Summary ---")
    print(f"Total comments processed: {stats['total']}")
    print(f"Replies sent: {stats['replied']}")
    print(f"Spam filtered: {stats['spam_filtered']}")
    print(f"Comments hearted: {stats['hearted']}")
    print(f"Errors: {stats['errors']}")


if __name__ == "__main__":
    main()