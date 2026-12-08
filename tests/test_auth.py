import pytest
from unittest.mock import Mock, patch, MagicMock, mock_open
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from auth import (
    load_channels_config,
    get_channel_config,
    get_credentials,
    get_youtube_service,
)


class TestAuth:
    @patch("auth.Path.exists")
    @patch("builtins.open")
    @patch("yaml.safe_load")
    def test_load_channels_config(self, mock_yaml, mock_open, mock_exists):
        mock_exists.return_value = True
        mock_yaml.return_value = {
            "channels": [{"name": "main", "client_secrets": "config/client_secrets_main.json"}],
            "active_channel": "main",
        }
        config = load_channels_config()
        assert config["active_channel"] == "main"
        assert len(config["channels"]) == 1

    def test_get_channel_config_found(self):
        with patch("auth.load_channels_config") as mock_load:
            mock_load.return_value = {
                "channels": [{"name": "main", "client_secrets": "config/client_secrets_main.json"}],
                "active_channel": "main",
            }
            channel = get_channel_config("main")
            assert channel["name"] == "main"

    def test_get_channel_config_not_found(self):
        with patch("auth.load_channels_config") as mock_load:
            mock_load.return_value = {"channels": [], "active_channel": "main"}
            with pytest.raises(ValueError):
                get_channel_config("nonexistent")

    @patch("auth.Credentials")
    @patch("auth.Request")
    @patch("auth.pickle.load")
    @patch("auth.Path.exists")
    @patch("builtins.open", new_callable=mock_open)
    def test_get_credentials_from_cache(self, mock_file, mock_exists, mock_pickle, mock_request, mock_creds):
        mock_exists.return_value = True
        mock_creds_instance = Mock()
        mock_creds_instance.valid = True
        mock_pickle.return_value = mock_creds_instance

        with patch("auth.get_channel_config") as mock_channel:
            mock_channel.return_value = {
                "client_secrets": "config/client_secrets_main.json",
                "token_file": "token_main.json",
            }
            creds = get_credentials("main")
            assert creds == mock_creds_instance
            mock_file.assert_called()
            call_args = mock_file.call_args[0][0]
            assert "config" in str(call_args) and "tokens" in str(call_args) and "token_main.json" in str(call_args)

    @patch("auth.build")
    @patch("auth.get_credentials")
    def test_get_youtube_service(self, mock_get_creds, mock_build):
        mock_creds = Mock()
        mock_get_creds.return_value = mock_creds
        mock_service = Mock()
        mock_build.return_value = mock_service

        service = get_youtube_service("main")
        assert service == mock_service
        mock_build.assert_called_once_with("youtube", "v3", credentials=mock_creds)


class TestUploadVideo:
    @patch("upload_video.get_youtube_service")
    @patch("upload_video.MediaFileUpload")
    def test_build_video_body(self, mock_media, mock_yt):
        from upload_video import build_video_body

        body = build_video_body(
            title="Test Title",
            description="Test Description",
            tags=["tag1", "tag2"],
            category_id="22",
            privacy_status="private",
        )

        assert body["snippet"]["title"] == "Test Title"
        assert body["snippet"]["description"] == "Test Description"
        assert body["snippet"]["tags"] == ["tag1", "tag2"]
        assert body["status"]["privacyStatus"] == "private"

    def test_parse_tags(self):
        from upload_video import parse_tags

        assert parse_tags("tag1, tag2, tag3") == ["tag1", "tag2", "tag3"]
        assert parse_tags("tag1,tag2") == ["tag1", "tag2"]
        assert parse_tags("") == []
        assert parse_tags(None) == []


class TestSEOOptimizer:
    def test_generate_title_options(self):
        from seo_optimizer import generate_title_options

        titles = generate_title_options("gaming", ["walkthrough", "tips"], "clickworthy")
        assert len(titles) > 0
        assert all("gaming" in t.lower() for t in titles)

    def test_generate_description(self):
        from seo_optimizer import generate_description

        desc = generate_description("Test", "gaming", ["walkthrough", "tips"])
        assert "walkthrough" in desc.lower()
        assert "tips" in desc.lower()

    def test_generate_tags(self):
        from seo_optimizer import generate_tags

        tags = generate_tags("gaming", ["walkthrough"], ["guide", "tips"])
        assert "gaming" in tags
        assert "walkthrough" in tags

    def test_analyze_title(self):
        from seo_optimizer import analyze_title

        analysis = analyze_title("How to Play Game: 10 Tips for Beginners!")
        assert analysis["length"] > 0
        assert analysis["has_numbers"] is True
        assert analysis["has_exclamation"] is True
        assert analysis["score"] > 0


class TestThumbnailGenerator:
    @patch("generate_thumbnail.ImageFont.truetype")
    @patch("generate_thumbnail.Image.new")
    def test_generate_thumbnail(self, mock_image_new, mock_truetype):
        from generate_thumbnail import generate_thumbnail
        from PIL import Image

        mock_img = Mock(spec=Image.Image)
        mock_img.width = 1280
        mock_img.height = 720
        mock_image_new.return_value = mock_img

        mock_font = Mock()
        mock_font.getbbox.return_value = (0, 0, 100, 50)
        mock_truetype.return_value = mock_font

        with patch("generate_thumbnail.ImageDraw.Draw") as mock_draw:
            mock_draw_instance = Mock()
            mock_draw.return_value = mock_draw_instance
            mock_draw_instance.textbbox.return_value = (0, 0, 100, 50)

            result = generate_thumbnail("Test Text", template="default", output_path="test.jpg")
            assert result == "test.jpg"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])