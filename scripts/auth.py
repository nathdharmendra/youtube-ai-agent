import os
import json
import pickle
from pathlib import Path
from typing import Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import yaml
from dotenv import load_dotenv

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtubepartner",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]

CONFIG_DIR = Path(__file__).parent.parent / "config"
TOKEN_DIR = CONFIG_DIR / "tokens"
TOKEN_DIR.mkdir(exist_ok=True)


def load_channels_config() -> dict:
    config_path = CONFIG_DIR / "channels.yaml"
    if config_path.exists():
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    return {"channels": [], "active_channel": "main"}


def get_channel_config(channel_name: Optional[str] = None) -> dict:
    config = load_channels_config()
    channel_name = channel_name or config.get("active_channel", "main")
    for ch in config.get("channels", []):
        if ch["name"] == channel_name:
            return ch
    raise ValueError(f"Channel '{channel_name}' not found in config")


def get_credentials(channel_name: Optional[str] = None) -> Credentials:
    channel = get_channel_config(channel_name)
    client_secrets_path = CONFIG_DIR / channel["client_secrets"]
    token_path = TOKEN_DIR / channel["token_file"]

    creds = None
    if token_path.exists():
        with open(token_path, "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not client_secrets_path.exists():
                raise FileNotFoundError(
                    f"Client secrets not found: {client_secrets_path}. "
                    "Download from Google Cloud Console and place in config/"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_secrets_path), SCOPES
            )
            creds = flow.run_local_server(port=8080)

        with open(token_path, "wb") as token:
            pickle.dump(creds, token)

    return creds


def get_youtube_service(channel_name: Optional[str] = None):
    creds = get_credentials(channel_name)
    return build("youtube", "v3", credentials=creds)


def get_youtube_analytics_service(channel_name: Optional[str] = None):
    creds = get_credentials(channel_name)
    return build("youtubeAnalytics", "v2", credentials=creds)


def get_channel_id(channel_name: Optional[str] = None) -> str:
    youtube = get_youtube_service(channel_name)
    response = youtube.channels().list(part="id", mine=True).execute()
    items = response.get("items", [])
    if not items:
        raise ValueError("No channel found for authenticated user")
    return items[0]["id"]


if __name__ == "__main__":
    import sys
    channel = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        yt = get_youtube_service(channel)
        cid = get_channel_id(channel)
        print(f"Authenticated successfully!")
        print(f"Channel ID: {cid}")
    except Exception as e:
        print(f"Authentication failed: {e}")
        sys.exit(1)