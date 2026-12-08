#!/usr/bin/env python3
import argparse
import os
import sys
import csv
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from auth import get_youtube_service, get_channel_config
from upload_video import parse_tags, build_video_body, upload_video, progress_callback


def read_csv(filepath: str) -> List[Dict]:
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def read_json(filepath: str) -> List[Dict]:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_row(row: Dict, row_num: int) -> List[str]:
    errors = []
    if not row.get("file") or not os.path.exists(row["file"]):
        errors.append(f"Row {row_num}: Video file not found: {row.get('file', 'missing')}")
    if not row.get("title"):
        errors.append(f"Row {row_num}: Title is required")
    if row.get("schedule"):
        try:
            datetime.fromisoformat(row["schedule"].replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"Row {row_num}: Invalid schedule format (use ISO format)")
    return errors


def process_bulk_upload(
    youtube,
    rows: List[Dict],
    channel: Optional[str] = None,
    delay: int = 300,
    continue_on_error: bool = True,
    dry_run: bool = False,
) -> Dict:
    channel_config = get_channel_config(channel)
    stats = {"total": 0, "success": 0, "failed": 0, "skipped": 0, "errors": []}

    for i, row in enumerate(rows, 1):
        stats["total"] += 1
        print(f"\n[{i}/{len(rows)}] Processing: {row.get('title', 'Unknown')}")

        errors = validate_row(row, i)
        if errors:
            for err in errors:
                print(f"  Validation Error: {err}")
                stats["errors"].append(err)
            stats["failed"] += 1
            if not continue_on_error:
                break
            continue

        tags = parse_tags(row.get("tags", ""))
        publish_at = None
        if row.get("schedule"):
            publish_at = row["schedule"]
            if "T" not in publish_at:
                publish_at += "T00:00:00Z"

        body = build_video_body(
            title=row["title"],
            description=row.get("description", ""),
            tags=tags,
            category_id=row.get("category", "22"),
            privacy_status=row.get("privacy", "private"),
            language=row.get("language", "en"),
            license=row.get("license", "youtube"),
            playlist_id=row.get("playlist"),
            publish_at=publish_at,
        )

        thumb = row.get("thumb") if row.get("thumb") and os.path.exists(row["thumb"]) else None

        if dry_run:
            print(f"  [DRY RUN] Would upload: {row['title']}")
            print(f"    File: {row['file']}")
            print(f"    Privacy: {row.get('privacy', 'private')}")
            if publish_at:
                print(f"    Scheduled: {publish_at}")
            stats["success"] += 1
            continue

        try:
            print(f"  Uploading: {row['title']}...")
            result = upload_video(
                youtube,
                row["file"],
                body,
                thumbnail_path=thumb,
                playlist_id=row.get("playlist"),
                notify_subscribers=row.get("notify", "").lower() == "true",
                on_progress=progress_callback,
            )
            video_id = result.get("id")
            print(f"  Success! Video ID: {video_id}")
            stats["success"] += 1

            if i < len(rows):
                print(f"  Waiting {delay}s before next upload...")
                time.sleep(delay)

        except Exception as e:
            error_msg = f"Row {i} ({row['title']}): {e}"
            print(f"  Error: {e}")
            stats["errors"].append(error_msg)
            stats["failed"] += 1
            if not continue_on_error:
                break

    return stats


def main():
    parser = argparse.ArgumentParser(description="Bulk upload videos to YouTube")
    parser.add_argument("--csv", help="CSV file with video metadata")
    parser.add_argument("--json", help="JSON file with video metadata")
    parser.add_argument("--channel", help="Channel name from config")
    parser.add_argument("--delay", type=int, default=300, help="Delay between uploads (seconds)")
    parser.add_argument("--continue-on-error", action="store_true", help="Continue on upload failure")
    parser.add_argument("--stop-on-error", action="store_true", help="Stop on first error")
    parser.add_argument("--dry-run", action="store_true", help="Preview without uploading")
    parser.add_argument("--output", help="Save results to JSON file")

    args = parser.parse_args()

    if not args.csv and not args.json:
        print("Error: Provide --csv or --json file")
        sys.exit(1)

    if args.csv:
        rows = read_csv(args.csv)
    else:
        rows = read_json(args.json)

    if not rows:
        print("No rows to process")
        sys.exit(0)

    print(f"Loaded {len(rows)} videos from {args.csv or args.json}")
    if args.dry_run:
        print("DRY RUN MODE - No uploads will be performed")

    try:
        youtube = get_youtube_service(args.channel)
        channel_config = get_channel_config(args.channel)
        print(f"Channel: {channel_config.get('display_name', args.channel)}")

        continue_on_error = not args.stop_on_error
        stats = process_bulk_upload(
            youtube,
            rows,
            channel=args.channel,
            delay=args.delay,
            continue_on_error=continue_on_error,
            dry_run=args.dry_run,
        )

        print("\n" + "=" * 50)
        print("BULK UPLOAD SUMMARY")
        print("=" * 50)
        print(f"Total:     {stats['total']}")
        print(f"Success:   {stats['success']}")
        print(f"Failed:    {stats['failed']}")
        print(f"Skipped:   {stats['skipped']}")

        if stats["errors"]:
            print(f"\nErrors:")
            for err in stats["errors"]:
                print(f"  - {err}")

        if args.output:
            with open(args.output, "w") as f:
                json.dump(stats, f, indent=2)
            print(f"\nResults saved to {args.output}")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()