"""
Fetch full statistics and metadata for a batch of YouTube video IDs.
Reads video IDs from the search results JSON file.

Usage:
    python tools/youtube_video_details.py [--input .tmp/search_results.json] [--output .tmp/video_details.json]
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from googleapiclient.discovery import build

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def parse_duration(duration_str: str) -> int:
    """Convert ISO 8601 duration (PT1H2M3S) to total seconds."""
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration_str or "")
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def fetch_video_details(api_key: str, video_ids: list[str]) -> list[dict]:
    """Fetch details for video IDs in batches of 50."""
    youtube = build("youtube", "v3", developerKey=api_key)
    all_details = []
    quota_used = 0

    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        request = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(batch),
        )
        response = request.execute()
        quota_used += 1

        for item in response.get("items", []):
            snippet = item["snippet"]
            stats = item.get("statistics", {})
            content = item.get("contentDetails", {})

            all_details.append({
                "videoId": item["id"],
                "title": snippet["title"],
                "channelId": snippet["channelId"],
                "channelTitle": snippet["channelTitle"],
                "publishedAt": snippet["publishedAt"],
                "description": snippet["description"],
                "tags": snippet.get("tags", []),
                "categoryId": snippet.get("categoryId", ""),
                "viewCount": int(stats.get("viewCount", 0)),
                "likeCount": int(stats.get("likeCount", 0)),
                "commentCount": int(stats.get("commentCount", 0)),
                "duration": content.get("duration", ""),
                "durationSeconds": parse_duration(content.get("duration", "")),
            })

    print(f"  Quota used: {quota_used} units for {len(video_ids)} videos")
    return all_details


def main():
    parser = argparse.ArgumentParser(description="Fetch YouTube video details")
    parser.add_argument("--input", default=str(PROJECT_ROOT / ".tmp" / "search_results.json"),
                        help="Input JSON with search results")
    parser.add_argument("--output", default=str(PROJECT_ROOT / ".tmp" / "video_details.json"),
                        help="Output JSON file path")
    args = parser.parse_args()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY not set in .env")
        sys.exit(1)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}")
        sys.exit(1)

    with open(input_path) as f:
        search_results = json.load(f)

    video_ids = list({v["videoId"] for v in search_results})
    print(f"Fetching details for {len(video_ids)} unique videos...")

    details = fetch_video_details(api_key, video_ids)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(details, f, indent=2)

    print(f"Saved {len(details)} video details to: {output_path}")


if __name__ == "__main__":
    main()
