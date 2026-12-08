# YouTube Automation Setup Guide

Complete setup instructions for YouTube Data API v3 and automation tools.

## Prerequisites

- Google Account
- Google Cloud Console access
- Python 3.10+
- Git

## 1. Google Cloud Console Setup

### Create Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **Select a project** → **New Project**
3. Name: `YouTube Automation` (or your choice)
4. Click **Create**

### Enable APIs

1. Navigate to **APIs & Services** → **Library**
2. Search and enable:
   - **YouTube Data API v3**
   - **YouTube Analytics API** (optional)
   - **Google Sheets API** (optional, for analytics export)

### Create OAuth 2.0 Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. Configure consent screen if prompted:
   - **User Type**: External
   - **App name**: YouTube Automation
   - **User support email**: Your email
   - **Developer contact**: Your email
   - Save and continue through scopes
4. **Application type**: Desktop app
5. **Name**: YouTube Automation Desktop
6. Click **Create**
7. **Download JSON** → Save as `config/client_secrets_main.json`

### For Multiple Channels

Repeat OAuth creation for each channel:
- `config/client_secrets_gaming.json`
- `config/client_secrets_shorts.json`

## 2. Local Environment Setup

### Clone Repository

```bash
git clone <your-repo-url>
cd youtube-automation
```

### Python Environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### Configure Environment

```bash
cp config/.env.example config/.env
```

Edit `config/.env` with your credentials:

```env
YOUTUBE_CLIENT_ID=your_client_id.apps.googleusercontent.com
YOUTUBE_CLIENT_SECRET=your_client_secret
YOUTUBE_REDIRECT_URI=http://localhost:8080/oauth2callback
```

### First Authentication

Run the auth script for each channel:

```bash
python scripts/auth.py main
python scripts/auth.py gaming
python scripts/auth.py shorts
```

This will:
1. Open browser for Google login
2. Request permissions
3. Save token to `config/token_<channel>.json`

## 3. Channel Configuration

Edit `config/channels.yaml` with your channel details:

```yaml
channels:
  - name: "main"
    display_name: "My Main Channel"
    client_secrets: "config/client_secrets_main.json"
    token_file: "config/token_main.json"
    default_playlist: "uploads"
    branding:
      logo: "assets/logos/main_logo.png"
      watermark: "assets/logos/main_watermark.png"
      color: "#FF0000"
  - name: "gaming"
    display_name: "Gaming Channel"
    client_secrets: "config/client_secrets_gaming.json"
    token_file: "config/token_gaming.json"
    default_playlist: "gaming-videos"

active_channel: "main"
```

## 4. Assets Setup

### Fonts

Download and place in `assets/fonts/`:
- [Bebas Neue](https://fonts.google.com/specimen/Bebas+Neue) - Bold, good for thumbnails
- [Montserrat](https://fonts.google.com/specimen/Montserrat) - Clean, modern
- [Oswald](https://fonts.google.com/specimen/Oswald) - Condensed, impactful

### Logos/Watermarks

Place in `assets/logos/`:
- `main_logo.png` - Channel logo (transparent background)
- `main_watermark.png` - Small watermark (100x100px)
- `gaming_logo.png`, `gaming_watermark.png`, etc.

### Thumbnail Templates

Place base images in `assets/templates/`:
- `gaming_base.jpg` - Gaming style background
- `tech_base.jpg` - Tech style background
- etc.

## 5. Optional Integrations

### Google Sheets (Analytics Export)

1. Create [Google Service Account](https://console.cloud.google.com/iam-admin/serviceaccounts)
2. Grant **Editor** role on your spreadsheet
3. Download JSON key → `config/google_sheets_credentials.json`
4. Share your spreadsheet with the service account email
5. Copy Spreadsheet ID from URL → Set `GOOGLE_SHEETS_SPREADSHEET_ID` in `.env`

### OpenAI (AI Title/Description Generation)

1. Get API key from [OpenAI Platform](https://platform.openai.com/)
2. Add to `.env`: `OPENAI_API_KEY=sk-...`

### Email Reports

1. Enable 2FA on Gmail
2. Generate [App Password](https://myaccount.google.com/apppasswords)
3. Add to `.env`:
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
REPORT_RECIPIENTS=email1@example.com,email2@example.com
```

## 6. Test Everything

### Test Upload

```bash
python scripts/upload_video.py \
  -f "test_video.mp4" \
  -t "Test Upload" \
  -d "Test description" \
  --tags "test,automation" \
  --privacy private
```

### Test Thumbnail

```bash
python scripts/generate_thumbnail.py \
  --text "Test Thumbnail" \
  --template gaming \
  --output test_thumb.jpg
```

### Test SEO

```bash
python scripts/seo_optimizer.py \
  --topic "gaming tutorial" \
  --style educational
```

### Test Analytics

```bash
python scripts/fetch_analytics.py \
  --days 7 \
  --report overview \
  -o test_analytics.csv
```

### Test Scheduler

```bash
# Add a test job
python scripts/scheduler.py add \
  -f "test_video.mp4" \
  -t "Scheduled Test" \
  --run-date "$(date -d '+5 minutes' -Iseconds)"

# Run scheduler (checks every 60s)
python scripts/scheduler.py run
```

## 7. GitHub Actions Setup (Optional)

For automated CI/CD:

1. Go to your GitHub repo → **Settings** → **Secrets and variables** → **Actions**
2. Add repository secrets:
   - `GOOGLE_CLOUD_CREDENTIALS` - Full JSON content of service account
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REDIRECT_URI`
   - `YOUTUBE_TOKEN_MAIN` - Token JSON content
   - `GOOGLE_SHEETS_CREDENTIALS` - Service account JSON
   - `GOOGLE_SHEETS_SPREADSHEET_ID`
   - `SLACK_WEBHOOK_URL` (optional)

3. Enable workflows in `.github/workflows/`

## 8. Production Checklist

- [ ] All API quotas reviewed (YouTube: 10,000 units/day default)
- [ ] OAuth consent screen published (for production use)
- [ ] Tokens backed up securely
- [ ] Rate limiting configured (300s between uploads)
- [ ] Logs directory created and writable
- [ ] Scheduled jobs tested
- [ ] Error notifications configured
- [ ] Backup strategy for tokens and config

## Troubleshooting

### Common Issues

**"Quota exceeded"**
- Check API usage in Cloud Console
- Implement exponential backoff
- Request quota increase

**"Invalid credentials"**
- Re-run auth script
- Check token expiration
- Verify client secrets match

**"Video file not found"**
- Use absolute paths
- Check file permissions
- Verify file exists before upload

**"Thumbnail upload failed"**
- Max 2MB, 1280x720
- JPG/PNG only
- Check file exists

### Logs

Check `logs/youtube_automation.log` for detailed errors.

## Security Best Practices

1. **Never commit** `config/.env`, `config/token_*.json`, `config/client_secrets_*.json`
2. Use GitHub Secrets for CI/CD
3. Rotate OAuth tokens periodically
4. Limit API key restrictions in Cloud Console
5. Use service accounts for server-to-server auth

## Support

- [YouTube Data API Docs](https://developers.google.com/youtube/v3)
- [YouTube Analytics API Docs](https://developers.google.com/youtube/analytics)
- [Google Auth Library](https://googleapis.github.io/google-auth-library-python/)