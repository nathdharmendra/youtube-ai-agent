#!/usr/bin/env python3
import argparse
import os
import sys
import time
from pathlib import Path
from typing import Optional, List
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from auth import get_youtube_service, get_channel_config, load_channels_config


def parse_tags(tags_str: str) -> List[str]:
    if not tags_str:
        return []
    return [tag.strip() for tag in tags_str.split(",") if tag.strip()]


def build_video_body(
    title: str,
    description: str,
    tags: List[str],
    category_id: str = "22",
    privacy_status: str = "private",
    language: str = "en",
    license: str = "youtube",
    embeddable: bool = True,
    public_stats_viewable: bool = True,
    playlist_id: Optional[str] = None,
    publish_at: Optional[str] = None,
    location: Optional[dict] = None,
    recording_date: Optional[str] = None,
) -> dict:
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:50],
            "categoryId": category_id,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": privacy_status,
            "license": license,
            "embeddable": embeddable,
            "publicStatsViewable": public_stats_viewable,
            "selfDeclaredMadeForKids": False,
        },
    }

    if publish_at:
        body["status"]["publishAt"] = publish_at
        body["status"]["privacyStatus"] = "private"

    if location:
        body["recordingDetails"] = {"location": location}

    if recording_date:
        body["recordingDetails"] = body.get("recordingDetails", {})
        body["recordingDetails"]["recordingDate"] = recording_date

    return body


def upload_video(
    youtube,
    video_path: str,
    body: dict,
    thumbnail_path: Optional[str] = None,
    playlist_id: Optional[str] = None,
    notify_subscribers: bool = False,
    on_progress=None,
    approved: bool = False,
) -> dict:
    if approved is not True:
        raise PermissionError(
            "Upload blocked: explicit user approval is required."
        )
    status = body.get("status", {})

    if status.get("privacyStatus") != "private":
        raise PermissionError("Only private uploads are allowed.")

    if status.get("publishAt"):
        raise PermissionError("Scheduled publishing is disabled.")
    media = MediaFileUpload(
        video_path,
        chunksize=10 * 1024 * 1024,
        resumable=True,
        mimetype="video/*",
    )
    request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=media,
        notifySubscribers=notify_subscribers,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status and on_progress:
            on_progress(status.progress() * 100)

    video_id = response.get("id")
    print(f"Video uploaded successfully! Video ID: {video_id}")

    if thumbnail_path and os.path.exists(thumbnail_path):
        set_thumbnail(youtube, video_id, thumbnail_path)

    if playlist_id:
        add_to_playlist(youtube, video_id, playlist_id)

    return response


def set_thumbnail(youtube, video_id: str, thumbnail_path: str):
    try:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path, mimetype="image/*"),
        ).execute()
        print(f"Thumbnail set for video {video_id}")
    except HttpError as e:
        print(f"Failed to set thumbnail: {e}")


def add_to_playlist(youtube, video_id: str, playlist_id: str):
    try:
        youtube.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
        print(f"Added video {video_id} to playlist {playlist_id}")
    except HttpError as e:
        print(f"Failed to add to playlist: {e}")


def progress_callback(progress: float):
    print(f"Upload progress: {progress:.1f}%", end="\r")


def main():
    parser = argparse.ArgumentParser(description="Upload video to YouTube")
    parser.add_argument("-f", "--file", required=True, help="Video file path")
    parser.add_argument("-t", "--title", required=True, help="Video title")
    parser.add_argument("-d", "--description", default="", help="Video description")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    parser.add_argument("--thumb", help="Thumbnail image path")
    parser.add_argument(
        "--category", default="22", help="Category ID (default: 22 - People & Blogs)"
    )
    parser.add_argument(
        "--privacy",
        choices=["private", "unlisted", "public"],
        default="private",
        help="Privacy status",
    )
    parser.add_argument("--language", default="en", help="Video language")
    parser.add_argument(
        "--license",
        choices=["youtube", "creativeCommon"],
        default="youtube",
        help="License type",
    )
    parser.add_argument("--playlist", help="Playlist ID to add video to")
    parser.add_argument(
        "--schedule",
        help='Schedule publish time (ISO format: "2024-12-08T10:00:00Z")',
    )
    parser.add_argument(
        "--channel", help="Channel name from config (default: active channel)"
    )
    parser.add_argument(
        "--notify", action="store_true", help="Notify subscribers"
    )
    parser.add_argument(
        "--location", help='Location as "lat,lon" (e.g., "28.6139,77.2090")'
    )
    parser.add_argument(
        "--recording-date", help="Recording date (ISO format: 2024-12-01)"
    )

    args = parser.parse_args()
    print("\n========== VIDEO UPLOAD REVIEW ==========")
    print(f"Title: {args.title}")
    print(f"Description: {args.description}")
    print(f"Tags: {args.tags}")
    print(f"Thumbnail: {args.thumb or 'None'}")
    print(f"Video: {args.file}")
    print(f"Privacy requested: {args.privacy}")
    print(f"Scheduled time: {args.schedule or 'Not scheduled'}")
    print("=========================================")

    approval = input("Type YES to approve this upload: ").strip()

    if approval != "YES":
        print("Upload cancelled. Approval not received.")
        return
    if args.privacy != "private":
        print("Blocked: Only private uploads are allowed.")
        return

    if args.schedule:
        print("Blocked: Scheduled publishing is disabled.")
        return

    if not os.path.exists(args.file):
        print(f"Error: Video file not found: {args.file}")
        sys.exit(1)

    if args.thumb and not os.path.exists(args.thumb):
        print(f"Warning: Thumbnail file not found: {args.thumb}")
        args.thumb = None

    location = None
    if args.location:
        try:
            lat, lon = map(float, args.location.split(","))
            location = {"latitude": lat, "longitude": lon}
        except ValueError:
            print("Error: Location must be 'lat,lon'")
            sys.exit(1)

    try:
        youtube = get_youtube_service(args.channel)
        channel_config = get_channel_config(args.channel)

        playlist_id = args.playlist or channel_config.get("default_playlist")

        tags = parse_tags(args.tags)

        publish_at = None
        if args.schedule:
            publish_at = args.schedule
            if "T" not in publish_at:
                publish_at += "T00:00:00Z"

        body = build_video_body(
            title=args.title,
            description=args.description,
            tags=tags,
            category_id=args.category,
            privacy_status=args.privacy,
            language=args.language,
            license=args.license,
            playlist_id=playlist_id,
            publish_at=publish_at,
            location=location,
            recording_date=args.recording_date,
        )

        print(f"Uploading: {args.title}")
        print(f"Channel: {channel_config.get('display_name', args.channel)}")
        print(f"Privacy: {args.privacy}")
        if publish_at:
            print(f"Scheduled for: {publish_at}")

        upload_video(
            youtube,
            args.file,
            body,
            approved=True,
            thumbnail_path=args.thumb,
            playlist_id=playlist_id,
            notify_subscribers=args.notify,
            on_progress=progress_callback,
        )

        print("\nDone!")

    except HttpError as e:
        print(f"YouTube API Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()