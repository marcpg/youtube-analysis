# Weekly YouTube Analysis

## Objective
Generate a weekly report analyzing SAP-related YouTube content trends, delivered as a branded PDF report via email.

## Schedule
Every Monday at 9:00 AM (or manual trigger).

## Prerequisites
- `.env` configured with GOOGLE_API_KEY, GMAIL_SENDER, GMAIL_RECIPIENT
- `credentials.json` present (OAuth client)
- `token.json` present (generated on first run)
- Python dependencies installed (see `workflows/setup.md`)
- MPG logo file present at project root (`mpg.gif`)

## Search Queries
These queries run with `publishedAfter` set to 7 days ago, max 50 results each:

1. "SAP Basis" (order: relevance)
2. "SAP BTP" (order: relevance)
3. "SAP HANA administration" (order: relevance)
4. "SAP S/4HANA" (order: relevance)
5. "SAP Cloud Platform" (order: relevance)

**To modify queries:** Edit the `DEFAULT_QUERIES` list in `tools/youtube_search.py`.

## Pipeline Steps

### Step 1: Search YouTube
```bash
python3 tools/youtube_search.py --days-back 7 --max-results 50
```
Output: `.tmp/search_results.json`

### Step 2: Fetch Video Details
```bash
python3 tools/youtube_video_details.py
```
Output: `.tmp/video_details.json`

### Step 3: Fetch Channel Details
```bash
python3 tools/youtube_channel_details.py
```
Output: `.tmp/channel_details.json`

### Step 4: Analyze Data
```bash
python3 tools/analyze_data.py
```
Output: `.tmp/analysis.json`

### Step 5: Generate Charts
```bash
python3 tools/generate_charts.py
```
Output: `.tmp/charts/*.png` (6 chart images)

### Step 6: Build PDF Report (Agent-Driven)
This step is performed by Claude using the `canvas-design` skill — not a Python script.

**Inputs:** `.tmp/analysis.json`, `.tmp/charts/*.png`, `mpg.gif` (project root)
**Output:** `.tmp/report.pdf`

**Instructions for the agent:**
1. Read `.tmp/analysis.json` to get all report data
2. Read all chart images from `.tmp/charts/`
3. Invoke the `canvas-design` skill to create a multi-page branded PDF:
   - **Branding:** Use the MPG logo (`mpg.gif`) prominently on the title page and as a header/footer element on every page
   - **Style:** Professional, aesthetically pleasing, consistent color scheme
   - **Content:** Follow the 12-page report structure below
   - **Charts:** Embed all 6 chart PNGs at their corresponding pages
4. Save the output to `.tmp/report.pdf`

### Step 7: Send Email
```bash
python3 tools/send_email.py
```
Output: Email with PDF report attached, sent to GMAIL_RECIPIENT

### Running the Pipeline
```bash
# Steps 1-5 (automated data collection, analysis, charts)
python3 tools/run_pipeline.py

# Step 6: Agent invokes canvas-design skill to create PDF

# Step 7: Send email with PDF attached
python3 tools/send_email.py
```
Use `--dry-run` to stop after analysis, `--skip-email` to skip delivery.

## Quota Budget

Daily limit: 10,000 units

| Operation | Cost per Call | Planned Usage |
|-----------|---------------|---------------|
| Search | 100 | 500 (5 queries) |
| Videos list | 1 | 500 (500 videos) |
| Channels list | 1 | 50 (50 channels) |
| **Total** | | **~1,050 units** |

Well within daily limits for weekly runs.

## Report PDF Structure

| # | Page | Content |
|---|------|---------|
| 1 | Title | MPG logo (prominent), report title, date range, subtitle |
| 2 | Executive Summary | Key stats and highlights |
| 3 | Top Videos by Views | Top 10 list with stats |
| 4 | Top Videos by Engagement | Bar chart (top_videos_bar.png) |
| 5 | Topic Distribution | Pie chart (topic_distribution_pie.png) |
| 6 | Engagement by Topic | Bar chart (engagement_by_topic_bar.png) |
| 7 | Channel Leaderboard | Bar chart (channel_leaderboard_bar.png) |
| 8 | Trending Keywords | Bar chart (trending_keywords_bar.png) |
| 9 | Content Gaps | Recommendations text |
| 10 | Week-over-Week | Trend line (weekly_trend_line.png) or baseline message |
| 11 | Key Takeaways | Actionable insights |
| 12 | Methodology | Data sources and scope |

Every page includes the MPG logo for consistent branding.

## Error Handling

- **YouTube API quota exceeded:** Stop pipeline, log error. Retry next day.
- **OAuth token expired:** Auto-refresh handled by `google_auth.py`. If refresh fails, delete `token.json` and re-authenticate.
- **PDF creation fails:** Analysis JSON and charts are preserved in `.tmp/`. Re-invoke the canvas-design skill.
- **Email fails:** PDF is saved at `.tmp/report.pdf`. Share manually.
- **Few videos found (<10):** Still generate report with a note about low volume.

## Week-over-Week Tracking

After each successful run, `run_pipeline.py` copies `analysis.json` to `analysis_previous.json`. The next week's analysis automatically compares against this baseline. Trend data is available from the second week onward.

## Customization

### Adding search queries
Edit `DEFAULT_QUERIES` in `tools/youtube_search.py`.

### Adjusting topic categories
Edit `SAP_TOPICS` in `tools/analyze_data.py` to add/modify keyword buckets.

### Changing content gap thresholds
Edit `expected_interest` weights in `tools/analyze_data.py`.

### Modifying PDF design
Update the canvas-design skill invocation instructions in Step 6 above, or adjust the agent's prompt when invoking the skill.
