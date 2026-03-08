# YouTube Analysis — SAP Content Intelligence

A weekly automated pipeline that searches SAP-related YouTube content, analyzes trends, generates charts, and delivers a branded PDF report via email.

Built on the **WAT framework** (Workflows, Agents, Tools): deterministic Python scripts handle data collection and processing, while an AI agent handles orchestration and PDF generation.

## What It Does

Every week, the pipeline:
1. Searches YouTube for SAP-related videos published in the last 7 days
2. Fetches detailed stats for each video and its channel
3. Analyzes trends across topics, engagement, and keywords
4. Generates 6 charts (views, engagement, topic distribution, etc.)
5. Builds a 12-page branded PDF report using the `canvas-design` skill
6. Emails the report as an attachment

## Project Structure

```
tools/              # Python scripts (deterministic execution)
workflows/          # Markdown SOPs (agent instructions)
.tmp/               # Temporary files generated during a run (disposable)
.env                # API keys and environment variables
credentials.json    # Google OAuth client credentials
token.json          # OAuth token (auto-generated on first run)
mpg.gif             # MPG logo used in the PDF report
requirements.txt    # Python dependencies
```

## Setup

See [workflows/setup.md](workflows/setup.md) for full setup instructions. Quick summary:

**1. Enable Google Cloud APIs**
- YouTube Data API v3
- Gmail API

**2. Create credentials**
- API Key → add to `.env` as `GOOGLE_API_KEY`
- OAuth 2.0 Client ID (Desktop app) → save as `credentials.json`

**3. Configure `.env`**
```
GOOGLE_API_KEY=your-api-key-here
GMAIL_SENDER=your-email@gmail.com
GMAIL_RECIPIENT=recipient@gmail.com
```

**4. Install dependencies**
```bash
pip3 install -r requirements.txt
```

**5. Initialize OAuth**
```bash
python3 tools/google_auth.py
```

## Running the Pipeline

```bash
# Full pipeline (collect → analyze → chart → PDF → email)
python3 tools/run_pipeline.py

# Dry run (data collection and analysis only, no PDF or email)
python3 tools/run_pipeline.py --dry-run

# Skip email (generates PDF but does not send)
python3 tools/run_pipeline.py --skip-email
```

After steps 1–5 complete, the agent invokes the `canvas-design` skill to build the PDF, then runs `tools/send_email.py` to deliver it.

## Tools

| Script | Purpose |
|--------|---------|
| `run_pipeline.py` | Orchestrates steps 1–5 |
| `youtube_search.py` | Searches YouTube Data API v3 |
| `youtube_video_details.py` | Fetches video stats |
| `youtube_channel_details.py` | Fetches channel stats |
| `analyze_data.py` | Aggregates and scores the data |
| `generate_charts.py` | Renders 6 Plotly charts as PNG |
| `build_slides.py` | (Legacy) Google Slides builder |
| `send_email.py` | Sends PDF report via Gmail |
| `google_auth.py` | Handles OAuth token initialization |

## Search Queries

Default queries (configurable in `tools/youtube_search.py`):
- SAP Basis
- SAP BTP
- SAP HANA administration
- SAP S/4HANA
- SAP Cloud Platform

Each query fetches up to 50 results from the past 7 days (~1,050 API units total, well within the 10,000/day quota).

## Customization

- **Add search queries:** Edit `DEFAULT_QUERIES` in `tools/youtube_search.py`
- **Adjust topic categories:** Edit `SAP_TOPICS` in `tools/analyze_data.py`
- **Modify PDF design:** Update Step 6 instructions in `workflows/weekly_youtube_analysis.md`

## Troubleshooting

| Error | Fix |
|-------|-----|
| `GOOGLE_API_KEY not set` | Check `.env` is present and has the key |
| `Missing credentials.json` | Download OAuth client ID from Google Cloud Console |
| OAuth errors | Delete `token.json`, re-run `python3 tools/google_auth.py` |
| Quota exceeded | Wait until midnight PT for quota reset |
| Gmail send fails | Ensure `GMAIL_SENDER` matches the OAuth-authenticated account |
