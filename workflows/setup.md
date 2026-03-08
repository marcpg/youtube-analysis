# Project Setup

## Objective
Configure the SAP YouTube Analysis system for first run.

## Prerequisites
- A Google Cloud project (already have one)
- Python 3.10+ installed

## Step 1: Enable Google Cloud APIs

Go to [Google Cloud Console](https://console.cloud.google.com/apis/library) and enable:
1. **YouTube Data API v3** — for searching videos and fetching stats
2. **Google Slides API** — for creating presentations
3. **Gmail API** — for sending report emails
4. **Google Drive API** — for uploading chart images to embed in slides

## Step 2: Create Credentials

### API Key (for YouTube public data)
1. Go to APIs & Services → Credentials
2. Click "Create Credentials" → "API Key"
3. Restrict the key to YouTube Data API v3 (recommended)
4. Copy the key

### OAuth 2.0 Client ID (for Slides, Gmail, Drive)
1. Go to APIs & Services → Credentials
2. Click "Create Credentials" → "OAuth Client ID"
3. Application type: **Desktop app**
4. Download the JSON file
5. Save as `credentials.json` in the project root

## Step 3: Configure Environment

Edit `.env` in the project root:
```
GOOGLE_API_KEY=your-api-key-here
GMAIL_SENDER=your-email@gmail.com
GMAIL_RECIPIENT=your-email@gmail.com
```

## Step 4: Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

## Step 5: Initialize OAuth Token

Run the auth module to trigger the browser-based consent flow:
```bash
python3 tools/google_auth.py
```

This creates `token.json` which is reused automatically on subsequent runs.

**Required scopes:**
- Google Slides (create/edit presentations)
- Gmail (send emails)
- Google Drive (upload files)

## Step 6: Test with Dry Run

```bash
python3 tools/run_pipeline.py --dry-run
```

This runs the data collection and analysis steps without creating slides or sending email. Verify the output files in `.tmp/`.

## Step 7: Full Test Run

```bash
python3 tools/run_pipeline.py --skip-email
```

This creates the full slides deck without emailing. Check the Google Slides link in `.tmp/slides_id.txt`.

## Step 8: Full Pipeline

```bash
python3 tools/run_pipeline.py
```

This runs everything and sends the email with the report link.

## Troubleshooting

- **"GOOGLE_API_KEY not set"** — Make sure `.env` has the key and it's uncommented
- **"Missing credentials.json"** — Download OAuth client ID from Google Cloud Console
- **OAuth errors** — Delete `token.json` and re-run `python3 tools/google_auth.py`
- **Quota exceeded** — Wait until midnight PT for quota reset (10,000 units/day)
- **Gmail send fails** — Ensure GMAIL_SENDER matches the OAuth-authenticated account
