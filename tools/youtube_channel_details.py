"""
Fetch channel-level statistics for unique channels found in video data.

Usage:
    python tools/youtube_channel_details.py [--input .tmp/video_details.json] [--output .tmp/channel_details.json]
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from googleapiclient.discovery import build

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def fetch_channel_details(api_key: str, channel_ids: list[str]) -> list[dict]:
    """Fetch channel stats in batches of 50."""
    youtube = build("youtube", "v3", developerKey=api_key)
    all_details = []
    quota_used = 0

    for i in range(0, len(channel_ids), 50):
        batch = channel_ids[i:i + 50]
        request = youtube.channels().list(
            part="snippet,statistics",
            id=",".join(batch),
        )
        response = request.execute()
        quota_used += 1

        for item in response.get("items", []):
            snippet = item["snippet"]
            stats = item.get("statistics", {})

            all_details.append({
                "channelId": item["id"],
                "title": snippet["title"],
                "description": snippet.get("description", ""),
                "publishedAt": snippet["publishedAt"],
                "subscriberCount": int(stats.get("subscriberCount", 0)),
                "videoCount": int(stats.get("videoCount", 0)),
                "viewCount": int(stats.get("viewCount", 0)),
                "hiddenSubscriberCount": stats.get("hiddenSubscriberCount", False),
            })

    print(f"  Quota used: {quota_used} units for {len(channel_ids)} channels")
    return all_details


def main():
    parser = argparse.ArgumentParser(description="Fetch YouTube channel details")
    parser.add_argument("--input", default=str(PROJECT_ROOT / ".tmp" / "video_details.json"),
                        help="Input JSON with video details")
    parser.add_argument("--output", default=str(PROJECT_ROOT / ".tmp" / "channel_details.json"),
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
        videos = json.load(f)

    channel_ids = list({v["channelId"] for v in videos})
    print(f"Fetching details for {len(channel_ids)} unique channels...")

    details = fetch_channel_details(api_key, channel_ids)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(details, f, indent=2)

    print(f"Saved {len(details)} channel details to: {output_path}")


if __name__ == "__main__":
    main()
