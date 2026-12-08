# No-Code Workflow Integrations

Connect YouTube Automation with n8n, Zapier, Make (Integromat), Pabbly Connect.

## n8n Workflows

### 1. Auto-Upload on File Drop (Google Drive)

**Trigger:** Google Drive - File Created (folder: "To Upload")
**Actions:**
1. Download file from Google Drive
2. HTTP Request → POST to local API `/api/upload` (or use Execute Command)
3. Update Google Sheet with Video ID, URL, status
4. Send Slack/Discord notification

```json
{
  "name": "YouTube Auto Upload",
  "nodes": [
    {
      "name": "Google Drive Trigger",
      "type": "n8n-nodes-base.googleDriveTrigger",
      "parameters": {
        "folderId": "YOUR_FOLDER_ID",
        "pollTimes": {"item": [{"mode": "everyHour"}]}
      }
    },
    {
      "name": "Download File",
      "type": "n8n-nodes-base.googleDrive",
      "parameters": {
        "operation": "download",
        "fileId": "={{$json.id}}"
      }
    },
    {
      "name": "Upload to YouTube",
      "type": "n8n-nodes-base.executeCommand",
      "parameters": {
        "command": "python scripts/upload_video.py -f {{ $binary.file.data }} -t \"{{ $json.name }}\" --privacy private"
      }
    },
    {
      "name": "Notify Slack",
      "type": "n8n-nodes-base.slack",
      "parameters": {
        "channel": "#youtube-uploads",
        "text": "Uploaded: {{ $json.name }} - Video ID: {{ $json.stdout }}"
      }
    }
  ]
}
```

### 2. Daily Analytics to Notion

**Trigger:** Cron - Daily 7 AM
**Actions:**
1. HTTP Request → GET analytics from local API
2. Create Notion page with metrics
3. Update dashboard database

### 3. Comment Moderation Queue

**Trigger:** Webhook from YouTube (PubSubHubbub) or Cron hourly
**Actions:**
1. Fetch new comments via API
2. Filter spam with regex/AI
3. Create Notion tasks for manual review
4. Auto-reply to positive comments

## Zapier Zaps

### Zap 1: New Video → Social Media Posts

**Trigger:** YouTube - New Video in Channel
**Actions:**
1. Formatter - Extract title, description, URL
2. Buffer/Hootsuite - Create posts for Twitter, LinkedIn, Facebook
3. Discord - Post to #announcements channel
4. Email - Send newsletter digest

### Zap 2: Google Form → Scheduled Upload

**Trigger:** Google Forms - New Response
**Fields:** Title, Description, Tags, Schedule Date, File URL (Drive)
**Actions:**
1. Download file from Drive URL
2. Code step - Call upload API
3. Update Google Sheet with results
4. Send confirmation email

### Zap 3: Analytics Alert

**Trigger:** Schedule - Daily 8 AM
**Actions:**
1. Code step - Fetch analytics via API
2. Filter - If views < threshold
3. Slack/Email - Alert "Low performance: [Video Title]"

## Make (Integromat) Scenarios

### Scenario 1: Complete Video Pipeline

```
Google Drive (Watch Files)
    → Download File
    → OpenAI (Generate Title/Description/Tags)
    → YouTube (Upload Video)
    → YouTube (Set Thumbnail)
    → Google Sheets (Log Video ID, URL, Metrics)
    → Slack (Notify Team)
    → Discord (Post to Channel)
```

### Scenario 2: Shorts Repurposing

```
YouTube (New Video)
    → FFmpeg (Extract 60s clips)
    → YouTube (Upload as Shorts)
    → TikTok API (Cross-post)
    → Instagram Reels API (Cross-post)
```

### Scenario 3: Comment Sentiment Analysis

```
YouTube (Watch Comments - New)
    → OpenAI (Analyze Sentiment)
    → Router:
        → Positive: YouTube (Heart Comment) + Auto-reply
        → Negative: Slack (Alert Team) + Create Notion Task
        → Spam: YouTube (Hold for Review)
```

## Pabbly Connect Workflows

### Workflow 1: CSV Bulk Upload

1. **Trigger:** Google Sheets - New Row (CSV import)
2. **Action:** Iterator - Loop through rows
3. **Action:** YouTube - Upload Video (map fields)
4. **Action:** Google Sheets - Update Row with Video ID
5. **Action:** Email - Send completion report

### Workflow 2: Keyword Research → Content Calendar

1. **Trigger:** Schedule - Weekly Monday 9 AM
2. **Action:** Ahrefs/Semrush API - Get trending keywords
3. **Action:** OpenAI - Generate video ideas
4. **Action:** Notion - Create content calendar entries
5. **Action:** Google Calendar - Schedule recording/editing

## Custom Webhook API (For All Platforms)

Create a simple FastAPI server to receive webhooks:

```python
# api_server.py
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
import subprocess
import uuid

app = FastAPI()

class UploadRequest(BaseModel):
    file_path: str
    title: str
    description: str = ""
    tags: str = ""
    privacy: str = "private"
    schedule: str = None

jobs = {}

@app.post("/api/upload")
async def upload_video(request: UploadRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid8())[:8]
    jobs[job_id] = {"status": "queued", "request": request.dict()}

    def run_upload():
        jobs[job_id]["status"] = "processing"
        cmd = [
            "python", "scripts/upload_video.py",
            "-f", request.file_path,
            "-t", request.title,
            "-d", request.description,
            "--tags", request.tags,
            "--privacy", request.privacy,
        ]
        if request.schedule:
            cmd.extend(["--schedule", request.schedule])

        result = subprocess.run(cmd, capture_output=True, text=True)
        jobs[job_id]["status"] = "completed" if result.returncode == 0 else "failed"
        jobs[job_id]["result"] = result.stdout
        jobs[job_id]["error"] = result.stderr

    background_tasks.add_task(run_upload)
    return {"job_id": job_id, "status": "queued"}

@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    return jobs.get(job_id, {"error": "Job not found"})
```

Run: `uvicorn api_server:app --host 0.0.0.0 --port 8000`

Then call from any no-code platform:
```
POST http://your-server:8000/api/upload
{
  "file_path": "/path/to/video.mp4",
  "title": "My Video",
  "description": "Description here",
  "tags": "tag1,tag2",
  "privacy": "private"
}
```

## Webhook URLs for YouTube PubSubHubbub

Subscribe to real-time notifications:

```bash
# Subscribe to channel uploads
curl -X POST "https://pubsubhubbub.appspot.com/subscribe" \
  -d "hub.callback=https://your-domain.com/webhook/youtube" \
  -d "hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id=UCxxxxxx" \
  -d "hub.verify=sync" \
  -d "hub.mode=subscribe" \
  -d "hub.lease_seconds=2592000"
```

## Environment Variables for No-Code Platforms

Store securely in each platform's vault:

```
YOUTUBE_API_KEY=your_api_key
YOUTUBE_CLIENT_ID=your_client_id
YOUTUBE_CLIENT_SECRET=your_client_secret
YOUTUBE_REFRESH_TOKEN=your_refresh_token
GOOGLE_SHEETS_ID=your_spreadsheet_id
NOTION_TOKEN=your_notion_token
SLACK_WEBHOOK=your_slack_webhook
DISCORD_WEBHOOK=your_discord_webhook
OPENAI_API_KEY=your_openai_key
```

## Best Practices

1. **Rate Limiting**: Add delays between API calls (300s for uploads)
2. **Error Handling**: Use try/catch, retry logic, dead letter queues
3. **Idempotency**: Use video IDs as unique keys to prevent duplicates
4. **Monitoring**: Log all webhook calls, set up alerts for failures
5. **Testing**: Use YouTube's "private" privacy for test uploads
6. **Quotas**: Monitor daily quota usage (10,000 units default)