# YouTube Automation Toolkit

Complete automation suite for YouTube channel management: upload, thumbnails, SEO, analytics, shorts, scheduling, and more.

## Features

- 🎬 **Video Upload** - Bulk upload with metadata, scheduling, playlists
- 📱 **Shorts Automation** - Vertical video upload with optimized metadata
- 🖼️ **Thumbnail Generator** - Auto-generate branded thumbnails with text overlays
- 🔍 **SEO Optimizer** - Title/description/tags optimization with keyword research
- 📊 **Analytics Dashboard** - Fetch metrics to CSV/Google Sheets
- 💬 **Comment Manager** - Auto-reply, spam filter, heart best comments
- 📅 **Scheduler** - Cron/Task Scheduler integration for automated posting
- 🤖 **GitHub Actions** - CI/CD for automated workflows

## Quick Start

```bash
# Clone and setup
git clone <your-repo>
cd youtube-automation
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure credentials
cp config/.env.example config/.env
# Edit config/.env with your API keys

# Run upload
python scripts/upload_video.py --file "video.mp4" --title "My Video" --schedule "2024-12-08 10:00"
```

## Project Structure

```
youtube-automation/
├── scripts/              # Core automation scripts
│   ├── upload_video.py          # Main video upload
│   ├── upload_shorts.py         # Shorts upload
│   ├── generate_thumbnail.py    # Thumbnail generation
│   ├── seo_optimizer.py         # Title/desc/tags optimization
│   ├── fetch_analytics.py       # Analytics to CSV/Sheets
│   ├── manage_comments.py       # Comment automation
│   ├── scheduler.py             # Scheduling utilities
│   └── bulk_upload.py           # CSV/JSON bulk upload
├── config/               # Configuration files
│   ├── .env.example            # Environment template
│   ├── settings.yaml           # App settings
│   └── channels.yaml           # Multi-channel config
├── assets/               # Static assets
│   ├── fonts/                  # Custom fonts for thumbnails
│   ├── logos/                  # Channel logos/watermarks
│   └── templates/              # Thumbnail base templates
├── templates/            # Jinja2 templates
│   ├── description.j2          # Video description template
│   ├── community_post.j2       # Community post template
│   └── email_report.j2         # Analytics email template
├── docs/                 # Documentation
│   ├── SETUP_GUIDE.md          # Google Cloud/API setup
│   ├── WORKFLOWS.md            # n8n/Zapier/Make workflows
│   └── TROUBLESHOOTING.md      # Common issues
├── tests/                # Unit/integration tests
├── .github/workflows/    # GitHub Actions CI/CD
└── requirements.txt      # Python dependencies
```

## Required APIs & Setup

1. **YouTube Data API v3** - Google Cloud Console
2. **OAuth 2.0 Credentials** - Desktop app type
3. **Optional:** Google Sheets API, Gmail API, OpenAI API (for AI features)

See [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md) for detailed setup.

## Commands

```bash
# Upload single video
python scripts/upload_video.py -f video.mp4 -t "Title" -d "Description" --tags "tag1,tag2" --thumb thumb.jpg --schedule "2024-12-08 10:00"

# Upload Shorts
python scripts/upload_shorts.py -f short.mp4 -t "Short Title" --schedule "now"

# Generate thumbnail
python scripts/generate_thumbnail.py --text "Amazing Video!" --template gaming --output thumb.jpg

# SEO optimize
python scripts/seo_optimizer.py --title "My Video" --topic "gaming" --language "en"

# Fetch analytics (last 30 days)
python scripts/fetch_analytics.py --days 30 --output analytics.csv

# Manage comments
python scripts/manage_comments.py --video-id "VIDEO_ID" --auto-reply --filter-spam

# Bulk upload from CSV
python scripts/bulk_upload.py --csv videos.csv --delay 300

# Run scheduler (checks for scheduled uploads)
python scripts/scheduler.py --daemon
```

## GitHub Actions Workflows

- `.github/workflows/upload-scheduled.yml` - Auto-upload scheduled videos
- `.github/workflows/analytics-daily.yml` - Daily analytics fetch
- `.github/workflows/comment-moderation.yml` - Hourly comment check

## Multi-Channel Support

Configure multiple channels in `config/channels.yaml`:

```yaml
channels:
  - name: "main-channel"
    client_secrets: "config/client_secrets_main.json"
    token_file: "config/token_main.json"
  - name: "gaming-channel"
    client_secrets: "config/client_secrets_gaming.json"
    token_file: "config/token_gaming.json"
```

## Security

- Never commit `config/.env` or `config/token_*.json`
- Use GitHub Secrets for CI/CD credentials
- Rotate OAuth tokens periodically

## License

MIT License - Use freely for personal/commercial projects.