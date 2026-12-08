#!/usr/bin/env python3
import argparse
import os
import sys
import re
from pathlib import Path
from typing import Optional, List

sys.path.insert(0, str(Path(__file__).parent))
from auth import get_youtube_service, get_channel_config
from upload_video import parse_tags, build_video_body, upload_video, progress_callback


SHORTS_HASHTAGS = ["shorts", "youtubeshorts", "viral", "trending", "fyp"]


def is_short_video(duration_seconds: int) -> bool:
    return duration_seconds <= 60


def extract_hashtags_from_title(title: str) -> List[str]:
    return re.findall(r"#(\w+)", title)


def build_shorts_body(
    title: str,
    description: str,
    tags: List[str],
    privacy_status: str = "public",
    language: str = "en",
    category_id: str = "24",
    publish_at: Optional[str] = None,
) -> dict:
    hashtags = extract_hashtags_from_title(title)
    for tag in SHORTS_HASHTAGS:
        if tag not in hashtags:
            hashtags.append(tag)

    desc_with_tags = description
    if hashtags:
        desc_with_tags += "\n\n" + " ".join(f"#{h}" for h in hashtags[:3])

    body = build_video_body(
        title=title,
        description=desc_with_tags,
        tags=tags,
        category_id=category_id,
        privacy_status=privacy_status,
        language=language,
        license="youtube",
        publish_at=publish_at,
    )

    body["snippet"]["tags"] = list(set(body["snippet"]["tags"] + hashtags))[:50]

    return body


def main():
    parser = argparse.ArgumentParser(description="Upload YouTube Shorts")
    parser.add_argument("-f", "--file", required=True, help="Short video file path (vertical, <=60s)")
    parser.add_argument("-t", "--title", required=True, help="Short title (include #hashtags)")
    parser.add_argument("-d", "--description", default="", help="Description")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    parser.add_argument("--thumb", help="Thumbnail image path (optional)")
    parser.add_argument(
        "--privacy",
        choices=["private", "unlisted", "public"],
        default="public",
        help="Privacy status (default: public for Shorts)",
    )
    parser.add_argument("--language", default="en", help="Video language")
    parser.add_argument(
        "--schedule",
        help='Schedule publish time (ISO format: "2024-12-08T10:00:00Z")',
    )
    parser.add_argument("--channel", help="Channel name from config")
    parser.add_argument("--notify", action="store_true", help="Notify subscribers")
    parser.add_argument(
        "--category", default="24", help="Category ID (default: 24 - Entertainment)"
    )

    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"Error: Video file not found: {args.file}")
        sys.exit(1)

    if args.thumb and not os.path.exists(args.thumb):
        print(f"Warning: Thumbnail file not found: {args.thumb}")
        args.thumb = None

    try:
        youtube = get_youtube_service(args.channel)
        channel_config = get_channel_config(args.channel)

        tags = parse_tags(args.tags)

        publish_at = None
        if args.schedule:
            publish_at = args.schedule
            if "T" not in publish_at:
                publish_at += "T00:00:00Z"

        body = build_shorts_body(
            title=args.title,
            description=args.description,
            tags=tags,
            privacy_status=args.privacy,
            language=args.language,
            category_id=args.category,
            publish_at=publish_at,
        )

        print(f"Uploading Short: {args.title}")
        print(f"Channel: {channel_config.get('display_name', args.channel)}")
        print(f"Privacy: {args.privacy}")
        if publish_at:
            print(f"Scheduled for: {publish_at}")

        upload_video(
            youtube,
            args.file,
            body,
            thumbnail_path=args.thumb,
            notify_subscribers=args.notify,
            on_progress=progress_callback,
        )

        print("\nShort uploaded successfully!")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()