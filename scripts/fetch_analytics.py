#!/usr/bin/env python3
import argparse
import os
import sys
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

sys.path.insert(0, str(Path(__file__).parent))
from auth import get_youtube_analytics_service, get_channel_id, get_channel_config


METRICS = [
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "subscribersGained",
    "subscribersLost",
    "likes",
    "dislikes",
    "comments",
    "shares",
    "annotationClickThroughRate",
    "annotationCloseRate",
    "cardClickRate",
    "cardTeaserClickRate",
    "endScreenClickRate",
    "endScreenClickThroughRate",
]

DIMENSIONS = [
    "video",
    "day",
    "week",
    "month",
    "trafficSource",
    "playbackLocation",
    "deviceType",
    "operatingSystem",
    "subContinent",
    "country",
    "ageGroup",
    "gender",
    "liveOrOnDemand",
    "subscribedStatus",
    "creatorContentType",
]


def fetch_analytics(
    channel_id: str,
    start_date: str,
    end_date: str,
    metrics: List[str],
    dimensions: List[str],
    filters: Optional[str] = None,
    sort: Optional[str] = None,
    max_results: int = 1000,
) -> List[Dict]:
    analytics = get_youtube_analytics_service()

    request = analytics.reports().query(
        ids=f"channel=={channel_id}",
        startDate=start_date,
        endDate=end_date,
        metrics=",".join(metrics),
        dimensions=",".join(dimensions) if dimensions else None,
        filters=filters,
        sort=sort,
        maxResults=max_results,
    )

    response = request.execute()
    rows = response.get("rows", [])
    column_headers = response.get("columnHeaders", [])

    results = []
    for row in rows:
        record = {}
        for i, header in enumerate(column_headers):
            record[header["name"]] = row[i]
        results.append(record)

    return results


def fetch_video_analytics(
    channel_id: str,
    video_id: str,
    start_date: str,
    end_date: str,
) -> Dict:
    analytics = get_youtube_analytics_service()

    request = analytics.reports().query(
        ids=f"channel=={channel_id}",
        startDate=start_date,
        endDate=end_date,
        metrics=",".join(METRICS),
        filters=f"video=={video_id}",
        maxResults=1,
    )

    response = request.execute()
    rows = response.get("rows", [])
    column_headers = response.get("columnHeaders", [])

    if not rows:
        return {}

    record = {}
    for i, header in enumerate(column_headers):
        record[header["name"]] = rows[0][i]

    return record


def fetch_top_videos(
    channel_id: str,
    start_date: str,
    end_date: str,
    metric: str = "views",
    max_results: int = 50,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=[metric],
        dimensions=["video"],
        sort=f"-{metric}",
        max_results=max_results,
    )


def fetch_daily_stats(
    channel_id: str,
    start_date: str,
    end_date: str,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=METRICS,
        dimensions=["day"],
        sort="day",
    )


def fetch_traffic_sources(
    channel_id: str,
    start_date: str,
    end_date: str,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=["views", "estimatedMinutesWatched", "averageViewDuration"],
        dimensions=["trafficSource"],
        sort="-views",
    )


def fetch_geography(
    channel_id: str,
    start_date: str,
    end_date: str,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=["views", "estimatedMinutesWatched", "subscribersGained"],
        dimensions=["country"],
        sort="-views",
    )


def fetch_demographics(
    channel_id: str,
    start_date: str,
    end_date: str,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=["views", "averageViewDuration", "averageViewPercentage"],
        dimensions=["ageGroup", "gender"],
        sort="-views",
    )


def fetch_devices(
    channel_id: str,
    start_date: str,
    end_date: str,
) -> List[Dict]:
    return fetch_analytics(
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        metrics=["views", "estimatedMinutesWatched", "averageViewDuration"],
        dimensions=["deviceType", "operatingSystem"],
        sort="-views",
    )


def export_csv(data: List[Dict], filepath: str):
    if not data:
        print("No data to export")
        return

    fieldnames = list(data[0].keys())
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print(f"Exported {len(data)} rows to {filepath}")


def export_json(data: List[Dict], filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    print(f"Exported {len(data)} rows to {filepath}")


def export_google_sheets(data: List[Dict], spreadsheet_id: str, sheet_name: str):
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        creds_path = Path(__file__).parent.parent / "config" / "google_sheets_credentials.json"
        if not creds_path.exists():
            print("Google Sheets credentials not found")
            return

        creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
        gc = gspread.authorize(creds)
        sh = gc.open_by_key(spreadsheet_id)

        try:
            worksheet = sh.worksheet(sheet_name)
            sh.del_worksheet(worksheet)
        except gspread.WorksheetNotFound:
            pass

        worksheet = sh.add_worksheet(title=sheet_name, rows=len(data) + 10, cols=len(data[0]) + 5)

        if data:
            headers = list(data[0].keys())
            worksheet.append_row(headers)
            for row in data:
                worksheet.append_row([str(row.get(h, "")) for h in headers])

        print(f"Exported to Google Sheets: {sheet_name}")
    except Exception as e:
        print(f"Google Sheets export failed: {e}")


def main():
    parser = argparse.ArgumentParser(description="Fetch YouTube Analytics")
    parser.add_argument("--channel", help="Channel name from config")
    parser.add_argument("--days", type=int, default=30, help="Days to fetch (default: 30)")
    parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")
    parser.add_argument("--video-id", help="Specific video ID to analyze")
    parser.add_argument(
        "--report",
        choices=["overview", "daily", "top-videos", "traffic", "geography", "demographics", "devices", "all"],
        default="overview",
        help="Report type",
    )
    parser.add_argument("--metrics", help="Comma-separated metrics (default: all)")
    parser.add_argument("--dimensions", help="Comma-separated dimensions")
    parser.add_argument("--filters", help="API filters (e.g., 'video==VIDEO_ID')")
    parser.add_argument("--sort", help="Sort field (prefix with - for desc)")
    parser.add_argument("--max-results", type=int, default=1000, help="Max results")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument(
        "--format",
        choices=["csv", "json", "sheets"],
        default="csv",
        help="Output format",
    )
    parser.add_argument("--sheet-name", help="Google Sheets tab name")

    args = parser.parse_args()

    end_date = args.end_date or datetime.now().strftime("%Y-%m-%d")
    start_date = args.start_date or (datetime.now() - timedelta(days=args.days)).strftime("%Y-%m-%d")

    try:
        channel_config = get_channel_config(args.channel)
        channel_id = get_channel_id(args.channel)

        print(f"Channel: {channel_config.get('display_name', args.channel)}")
        print(f"Period: {start_date} to {end_date}")
        print(f"Report: {args.report}")

        data = []

        if args.video_id:
            result = fetch_video_analytics(channel_id, args.video_id, start_date, end_date)
            data = [result] if result else []
        elif args.report == "overview" or args.report == "all":
            data = fetch_analytics(
                channel_id=channel_id,
                start_date=start_date,
                end_date=end_date,
                metrics=args.metrics.split(",") if args.metrics else METRICS,
                dimensions=args.dimensions.split(",") if args.dimensions else ["day"],
                filters=args.filters,
                sort=args.sort,
                max_results=args.max_results,
            )
        elif args.report == "daily":
            data = fetch_daily_stats(channel_id, start_date, end_date)
        elif args.report == "top-videos":
            data = fetch_top_videos(channel_id, start_date, end_date, max_results=args.max_results)
        elif args.report == "traffic":
            data = fetch_traffic_sources(channel_id, start_date, end_date)
        elif args.report == "geography":
            data = fetch_geography(channel_id, start_date, end_date)
        elif args.report == "demographics":
            data = fetch_demographics(channel_id, start_date, end_date)
        elif args.report == "devices":
            data = fetch_devices(channel_id, start_date, end_date)

        if not data:
            print("No data returned")
            return

        if args.format == "csv":
            output_path = args.output or f"analytics_{args.report}_{start_date}_{end_date}.csv"
            export_csv(data, output_path)
        elif args.format == "json":
            output_path = args.output or f"analytics_{args.report}_{start_date}_{end_date}.json"
            export_json(data, output_path)
        elif args.format == "sheets":
            sheet_name = args.sheet_name or f"{args.report}_{start_date}"
            spreadsheet_id = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")
            if spreadsheet_id:
                export_google_sheets(data, spreadsheet_id, sheet_name)
            else:
                print("GOOGLE_SHEETS_SPREADSHEET_ID not set in environment")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()