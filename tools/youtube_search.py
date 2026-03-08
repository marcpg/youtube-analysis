"""
Search YouTube for SAP-related videos using the YouTube Data API v3.
Deduplicates results across multiple queries.

Usage:
    python tools/youtube_search.py [--days-back 7] [--max-results 50] [--output .tmp/search_results.json]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from googleapiclient.discovery import build

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Default SAP search queries
DEFAULT_QUERIES = [
    "SAP Basis",
    "SAP BTP",
    "SAP HANA administration",
    "SAP S/4HANA",
    "SAP Cloud Platform",
]


def search_youtube(api_key: str, query: str, published_after: str,
                   max_results: int = 50, order: str = "relevance") -> list[dict]:
    """Run a single YouTube search query. Returns list of video stubs."""
    youtube = build("youtube", "v3", developerKey=api_key)

    results = []
    next_page_token = None
    fetched = 0

    while fetched < max_results:
        page_size = min(50, max_results - fetched)
        request = youtube.search().list(
            q=query,
            part="snippet",
            type="video",
            maxResults=page_size,
            order=order,
            publishedAfter=published_after,
            pageToken=next_page_token,
        )
        response = request.execute()

        for item in response.get("items", []):
            snippet = item["snippet"]
            results.append({
                "videoId": item["id"]["videoId"],
                "title": snippet["title"],
                "channelId": snippet["channelId"],
                "channelTitle": snippet["channelTitle"],
                "publishedAt": snippet["publishedAt"],
                "description": snippet["description"],
                "query": query,
            })

        fetched += len(response.get("items", []))
        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break

    return results


def main():
    parser = argparse.ArgumentParser(description="Search YouTube for SAP videos")
    parser.add_argument("--queries", nargs="+", default=DEFAULT_QUERIES,
                        help="Search queries (default: SAP topic list)")
    parser.add_argument("--days-back", type=int, default=7,
                        help="How many days back to search (default: 7)")
    parser.add_argument("--max-results", type=int, default=50,
                        help="Max results per query (default: 50)")
    parser.add_argument("--order", default="relevance",
                        choices=["relevance", "viewCount", "date"],
                        help="Sort order (default: relevance)")
    parser.add_argument("--output", default=str(PROJECT_ROOT / ".tmp" / "search_results.json"),
                        help="Output JSON file path")
    args = parser.parse_args()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY not set in .env")
        sys.exit(1)

    published_after = (datetime.now(timezone.utc) - timedelta(days=args.days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")

    all_results = []
    seen_ids = set()
    total_quota = 0

    for query in args.queries:
        print(f"Searching: '{query}' (order={args.order}, max={args.max_results})...")
        results = search_youtube(api_key, query, published_after, args.max_results, args.order)
        total_quota += 100  # Each search.list call costs 100 units

        new_count = 0
        for video in results:
            if video["videoId"] not in seen_ids:
                seen_ids.add(video["videoId"])
                all_results.append(video)
                new_count += 1

        print(f"  Found {len(results)} results, {new_count} new (after dedup)")

    # Ensure output directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(all_results, f, indent=2)

    print(f"\nTotal: {len(all_results)} unique videos from {len(args.queries)} queries")
    print(f"Quota used: ~{total_quota} units")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
