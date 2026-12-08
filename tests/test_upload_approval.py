import sys
from pathlib import Path

sys.path.insert(0, 
str(Path(__file__).parent.parent / "scripts"))
import pytest
from unittest.mock import Mock

from upload_video import upload_video


def test_upload_blocked_without_approval():
    youtube = Mock()

    with pytest.raises(PermissionError):
        upload_video(
            youtube=youtube,
            video_path="test.mp4",
            body={"snippet": {"title": "Test"}, "status": {"privacyStatus": "private"}},
            approved=False,
        )

    youtube.videos.assert_not_called()


def test_upload_allowed_with_approval(tmp_path):
    video = tmp_path / "test.mp4"
    video.write_bytes(b"fake video data")

    youtube = Mock()
    request = youtube.videos.return_value.insert.return_value
    request.next_chunk.return_value = (None, {"id": "video123"})

    result = upload_video(
        youtube=youtube,
        video_path=str(video),
        body={"snippet": {"title": "Test"}, "status": {"privacyStatus": "private"}},
        approved=True,
    )

    assert result["id"] == "video123"
    youtube.videos.return_value.insert.assert_called_once()


def test_public_upload_blocked_without_approval():
    youtube = Mock()
    body = {"snippet": {"title": "Test"}, "status": {"privacyStatus": "public"}}

    with pytest.raises(PermissionError):
        upload_video(youtube, "test.mp4", body, approved=False)

    youtube.videos.assert_not_called()


def test_scheduled_upload_blocked_without_approval():
    youtube = Mock()
    body = {
        "snippet": {"title": "Test"},
        "status": {
            "privacyStatus": "private",
            "publishAt": "2026-12-10T10:00:00Z",
        },
    }

    with pytest.raises(PermissionError):
        upload_video(youtube, "test.mp4", body, approved=False)

    youtube.videos.assert_not_called()
def test_public_upload_blocked_even_with_approval():
    youtube = Mock()
    body = {"status": {"privacyStatus": "public"}}

    with pytest.raises(PermissionError):
        upload_video(youtube, "test.mp4", body, approved=True)

    youtube.videos.assert_not_called()


def test_unlisted_upload_blocked_even_with_approval():
    youtube = Mock()
    body = {"status": {"privacyStatus": "unlisted"}}

    with pytest.raises(PermissionError):
        upload_video(youtube, "test.mp4", body, approved=True)

    youtube.videos.assert_not_called()


def test_scheduled_upload_blocked_even_with_approval():
    youtube = Mock()
    body = {
        "status": {
            "privacyStatus": "private",
            "publishAt": "2026-12-10T10:00:00Z",
        }
    }

    with pytest.raises(PermissionError):
        upload_video(youtube, "test.mp4", body, approved=True)

    youtube.videos.assert_not_called()