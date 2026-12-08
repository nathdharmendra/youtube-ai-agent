#!/usr/bin/env python3
import argparse
import os
import sys
import time
import json
import subprocess
import signal
import msvcrt
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import yaml
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.memory import MemoryJobStore

sys.path.insert(0, str(Path(__file__).parent.parent / "config"))


SCHEDULE_FILE = Path(__file__).parent.parent / "config" / "schedule.json"
LOCK_FILE = SCHEDULE_FILE.with_suffix(".lock")


def schedule_file_lock():
    """Lock the schedule file to prevent concurrent access."""
    class FileLock:
        def __enter__(self):
            self.file = open(LOCK_FILE, "a+b")
            self.file.seek(0)
            if self.file.read(1) == b"":
                self.file.write(b"\0")
                self.file.flush()
            self.file.seek(0)
            msvcrt.locking(self.file.fileno(), msvcrt.LK_LOCK, 1)
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            self.file.seek(0)
            msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
            self.file.close()

    return FileLock()
LOG_FILE = Path(__file__).parent.parent / "logs" / "scheduler.log"
LOG_FILE.parent.mkdir(exist_ok=True)


def load_settings():
    settings_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


SETTINGS = load_settings()
SCHEDULER_CONFIG = SETTINGS.get("scheduler", {})


def load_schedule() -> List[Dict]:
    with schedule_file_lock():
        if SCHEDULE_FILE.exists():
            with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

def save_schedule(schedule: List[Dict]):
    with schedule_file_lock():
        with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
            json.dump(schedule, f, indent=2)


def update_schedule(update_func):
    """Safely read, update, and save the schedule under one lock."""
    with schedule_file_lock():
        if SCHEDULE_FILE.exists():
            with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
                schedule = json.load(f)
        else:
            schedule = []

        update_func(schedule)

        with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
            json.dump(schedule, f, indent=2)

def log_message(message: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"
    print(log_entry.strip())
    with open(LOG_FILE, "a") as f:
        f.write(log_entry)


def run_upload_job(job_data: Dict):
    log_message(f"Starting scheduled upload: {job_data.get('title', 'Unknown')}")

    cmd = [
        sys.executable,
        str(Path(__file__).parent / "upload_video.py"),
        "-f", job_data["file"],
        "-t", job_data["title"],
        "-d", job_data.get("description", ""),
        "--tags", job_data.get("tags", ""),
        "--privacy", job_data.get("privacy", "private"),
    ]

    if job_data.get("thumb"):
        cmd.extend(["--thumb", job_data["thumb"]])
    if job_data.get("playlist"):
        cmd.extend(["--playlist", job_data["playlist"]])
    if job_data.get("channel"):
        cmd.extend(["--channel", job_data["channel"]])
    if job_data.get("notify"):
        cmd.append("--notify")
    if job_data.get("category"):
        cmd.extend(["--category", job_data["category"]])
    if job_data.get("language"):
        cmd.extend(["--language", job_data["language"]])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if result.returncode == 0:
            log_message(f"Upload successful: {job_data['title']}")
            if "video_id" in job_data:
                log_message(f"Video ID: {job_data['video_id']}")
        else:
            log_message(f"Upload failed: {result.stderr}")
    except subprocess.TimeoutExpired:
        log_message(f"Upload timed out: {job_data['title']}")
    except Exception as e:
        log_message(f"Upload error: {e}")


def run_shorts_job(job_data: Dict):
    log_message(f"Starting scheduled Shorts upload: {job_data.get('title', 'Unknown')}")

    cmd = [
        sys.executable,
        str(Path(__file__).parent / "upload_shorts.py"),
        "-f", job_data["file"],
        "-t", job_data["title"],
        "-d", job_data.get("description", ""),
        "--tags", job_data.get("tags", ""),
        "--privacy", job_data.get("privacy", "public"),
    ]

    if job_data.get("thumb"):
        cmd.extend(["--thumb", job_data["thumb"]])
    if job_data.get("channel"):
        cmd.extend(["--channel", job_data["channel"]])
    if job_data.get("notify"):
        cmd.append("--notify")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        if result.returncode == 0:
            log_message(f"Shorts upload successful: {job_data['title']}")
        else:
            log_message(f"Shorts upload failed: {result.stderr}")
    except Exception as e:
        log_message(f"Shorts upload error: {e}")


def run_analytics_job(job_data: Dict):
    log_message(f"Starting scheduled analytics fetch")

    cmd = [
        sys.executable,
        str(Path(__file__).parent / "fetch_analytics.py"),
        "--report", job_data.get("report", "overview"),
        "--days", str(job_data.get("days", 7)),
        "--format", job_data.get("format", "csv"),
    ]

    if job_data.get("channel"):
        cmd.extend(["--channel", job_data["channel"]])
    if job_data.get("output"):
        cmd.extend(["-o", job_data["output"]])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode == 0:
            log_message(f"Analytics fetch successful")
        else:
            log_message(f"Analytics fetch failed: {result.stderr}")
    except Exception as e:
        log_message(f"Analytics error: {e}")


def run_comment_job(job_data: Dict):
    log_message(f"Starting scheduled comment management")

    cmd = [
        sys.executable,
        str(Path(__file__).parent / "manage_comments.py"),
        "--video-id", job_data["video_id"],
    ]

    if job_data.get("channel"):
        cmd.extend(["--channel", job_data["channel"]])
    if job_data.get("auto_reply"):
        cmd.append("--auto-reply")
    if job_data.get("filter_spam"):
        cmd.append("--filter-spam")
    if job_data.get("heart_best"):
        cmd.append("--heart-best")
    if job_data.get("max_replies"):
        cmd.extend(["--max-replies", str(job_data["max_replies"])])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode == 0:
            log_message(f"Comment management successful")
        else:
            log_message(f"Comment management failed: {result.stderr}")
    except Exception as e:
        log_message(f"Comment management error: {e}")


JOB_FUNCTIONS = {
    "upload": run_upload_job,
    "shorts": run_shorts_job,
    "analytics": run_analytics_job,
    "comments": run_comment_job,
}


def add_job(scheduler: BackgroundScheduler, job_data: Dict) -> str:
    job_type = job_data.get("type", "upload")
    trigger_type = job_data.get("trigger", "date")

    if trigger_type == "date":
        run_date = datetime.fromisoformat(job_data["run_date"])
        trigger = DateTrigger(run_date=run_date)
    elif trigger_type == "cron":
        trigger = CronTrigger(**job_data["cron"])
    elif trigger_type == "interval":
        from apscheduler.triggers.interval import IntervalTrigger
        trigger = IntervalTrigger(**job_data["interval"])
    else:
        raise ValueError(f"Unknown trigger type: {trigger_type}")

    job_func = JOB_FUNCTIONS.get(job_type)
    if not job_func:
        raise ValueError(f"Unknown job type: {job_type}")

    job = scheduler.add_job(
        job_func,
        trigger=trigger,
        args=[job_data],
        id=job_data.get("id"),
        name=job_data.get("name", job_data.get("title", "Unknown")),
        replace_existing=True,
    )

    return job.id


def start_scheduler(daemon: bool = False):
    scheduler = BackgroundScheduler(
        jobstores={"default": MemoryJobStore()},
        job_defaults={"coalesce": True, "max_instances": 1},
        timezone=SCHEDULER_CONFIG.get("timezone", "Asia/Kolkata"),
    )

    schedule = load_schedule()
    for job_data in schedule:
        try:
            job_id = add_job(scheduler, job_data)
            log_message(f"Loaded scheduled job: {job_id} ({job_data.get('name', 'Unknown')})")
        except Exception as e:
            log_message(f"Failed to load job {job_data.get('id')}: {e}")

    scheduler.start()
    log_message("Scheduler started")

    if daemon:
        try:
            while True:
                time.sleep(60)
        except (KeyboardInterrupt, SystemExit):
            scheduler.shutdown()
            log_message("Scheduler stopped")
    else:
        return scheduler


def add_scheduled_upload(
    file_path: str,
    title: str,
    run_date: str,
    description: str = "",
    tags: str = "",
    thumb: str = "",
    privacy: str = "private",
    playlist: str = "",
    channel: str = "",
    notify: bool = False,
    category: str = "22",
    language: str = "en",
    job_id: Optional[str] = None,
):


    job = {
        "id": job_id or f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "type": "upload",
        "name": title,
        "trigger": "date",
        "run_date": run_date,
        "file": file_path,
        "title": title,
        "description": description,
        "tags": tags,
        "thumb": thumb,
        "privacy": privacy,
        "playlist": playlist,
        "channel": channel,
        "notify": notify,
        "category": category,
        "language": language,
    }

    update_schedule(lambda schedule: 
    schedule.append(job))
    print(f"Scheduled upload: {title} at {run_date}")


def add_recurring_upload(
    file_path: str,
    title_template: str,
    cron_expr: Dict,
    description: str = "",
    tags: str = "",
    thumb: str = "",
    privacy: str = "private",
    playlist: str = "",
    channel: str = "",
    notify: bool = False,
    category: str = "22",
    language: str = "en",
    job_id: Optional[str] = None,
):

    job = {
        "id": job_id or f"recurring_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "type": "upload",
        "name": title_template,
        "trigger": "cron",
        "cron": cron_expr,
        "file": file_path,
        "title": title_template,
        "description": description,
        "tags": tags,
        "thumb": thumb,
        "privacy": privacy,
        "playlist": playlist,
        "channel": channel,
        "notify": notify,
        "category": category,
        "language": language,
    }

    update_schedule(lambda schedule:
    schedule.append(job))
    print(f"Scheduled recurring upload: {title_template} with cron {cron_expr}")


def list_jobs():
    schedule = load_schedule()
    if not schedule:
        print("No scheduled jobs")
        return

    print(f"{'ID':<30} {'Type':<12} {'Trigger':<10} {'Next Run':<20} {'Name'}")
    print("-" * 100)
    for job in schedule:
        next_run = job.get("run_date", job.get("cron", "N/A"))
        print(f"{job['id']:<30} {job['type']:<12} {job['trigger']:<10} {str(next_run):<20} {job['name']}")


def remove_job(job_id: str):
    def remove_matching_job(schedule):
        schedule[:] = [j for j in schedule if j["id"] != job_id]

    update_schedule(remove_matching_job)
    print(f"Removed job: {job_id}")

def clear_all_jobs():
    update_schedule(lambda schedule: schedule.clear())
    print("All jobs cleared")
def main():
    parser = argparse.ArgumentParser(description="YouTube Automation Scheduler")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    run_parser = subparsers.add_parser("run", help="Run scheduler")
    run_parser.add_argument("--daemon", action="store_true", help="Run as daemon")

    add_parser = subparsers.add_parser("add", help="Add scheduled upload")
    add_parser.add_argument("-f", "--file", required=True, help="Video file")
    add_parser.add_argument("-t", "--title", required=True, help="Video title")
    add_parser.add_argument("--run-date", required=True, help="Run date (ISO format)")
    add_parser.add_argument("-d", "--description", default="")
    add_parser.add_argument("--tags", default="")
    add_parser.add_argument("--thumb", default="")
    add_parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    add_parser.add_argument("--playlist", default="")
    add_parser.add_argument("--channel", default="")
    add_parser.add_argument("--notify", action="store_true")
    add_parser.add_argument("--category", default="22")
    add_parser.add_argument("--language", default="en")
    add_parser.add_argument("--id", help="Custom job ID")

    recurring_parser = subparsers.add_parser("add-recurring", help="Add recurring upload")
    recurring_parser.add_argument("-f", "--file", required=True)
    recurring_parser.add_argument("-t", "--title", required=True)
    recurring_parser.add_argument("--cron", required=True, help="Cron expression (e.g., '0 10 * * MON')")
    recurring_parser.add_argument("-d", "--description", default="")
    recurring_parser.add_argument("--tags", default="")
    recurring_parser.add_argument("--thumb", default="")
    recurring_parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    recurring_parser.add_argument("--playlist", default="")
    recurring_parser.add_argument("--channel", default="")
    recurring_parser.add_argument("--notify", action="store_true")
    recurring_parser.add_argument("--category", default="22")
    recurring_parser.add_argument("--language", default="en")
    recurring_parser.add_argument("--id", help="Custom job ID")

    list_parser = subparsers.add_parser("list", help="List scheduled jobs")

    remove_parser = subparsers.add_parser("remove", help="Remove job")
    remove_parser.add_argument("job_id", help="Job ID to remove")

    clear_parser = subparsers.add_parser("clear", help="Clear all jobs")

    args = parser.parse_args()

    if args.command == "run":
        start_scheduler(daemon=args.daemon)
    elif args.command == "add":
        add_scheduled_upload(
            file_path=args.file,
            title=args.title,
            run_date=args.run_date,
            description=args.description,
            tags=args.tags,
            thumb=args.thumb,
            privacy=args.privacy,
            playlist=args.playlist,
            channel=args.channel,
            notify=args.notify,
            category=args.category,
            language=args.language,
            job_id=args.id,
        )
    elif args.command == "add-recurring":
        cron_parts = args.cron.split()
        cron_dict = {}
        if len(cron_parts) == 5:
            cron_dict = {
                "minute": cron_parts[0],
                "hour": cron_parts[1],
                "day": cron_parts[2],
                "month": cron_parts[3],
                "day_of_week": cron_parts[4],
            }
        add_recurring_upload(
            file_path=args.file,
            title_template=args.title,
            cron_expr=cron_dict,
            description=args.description,
            tags=args.tags,
            thumb=args.thumb,
            privacy=args.privacy,
            playlist=args.playlist,
            channel=args.channel,
            notify=args.notify,
            category=args.category,
            language=args.language,
            job_id=args.id,
        )
    elif args.command == "list":
        list_jobs()
    elif args.command == "remove":
        remove_job(args.job_id)
    elif args.command == "clear":
        clear_all_jobs()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()