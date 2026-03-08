"""
Analyze collected YouTube data to produce insights.
Pure computation — no API calls.

Usage:
    python tools/analyze_data.py [--videos .tmp/video_details.json] [--channels .tmp/channel_details.json] [--output .tmp/analysis.json]
"""

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# SAP topic categories and their matching keywords
SAP_TOPICS = {
    "SAP Basis": ["sap basis", "basis admin", "sap netweaver", "sap kernel", "transport management"],
    "SAP BTP": ["sap btp", "business technology platform", "sap cloud foundry", "sap subaccount"],
    "SAP HANA": ["sap hana", "hana database", "hana studio", "hana administration"],
    "SAP S/4HANA": ["s/4hana", "s4hana", "sap s/4", "sap fiori", "sap gui"],
    "SAP Cloud Platform": ["sap cloud platform", "scp", "cloud connector", "sap integration suite"],
    "SAP Security": ["sap security", "sap authorization", "sap role", "sap grc"],
    "SAP Career": ["sap career", "sap certification", "sap job", "sap consultant", "sap salary"],
    "SAP Tutorial": ["sap tutorial", "sap training", "sap beginner", "sap learn", "sap course"],
}

# Common stopwords to exclude from keyword analysis
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "it", "this", "that", "are", "was", "be", "have",
    "has", "had", "do", "does", "did", "will", "would", "could", "should", "may",
    "can", "not", "no", "how", "what", "why", "when", "where", "who", "which",
    "your", "you", "my", "we", "our", "i", "me", "he", "she", "they", "them",
    "its", "all", "more", "most", "some", "any", "each", "every", "both",
    "new", "get", "use", "using", "used", "one", "two", "also", "just", "about",
    "up", "out", "so", "if", "than", "then", "very", "as", "into", "only", "over",
    "such", "after", "before", "between", "through", "during", "without", "again",
    "been", "being", "here", "there", "these", "those", "other", "like", "make",
    "know", "see", "part", "full", "video", "hindi", "english", "tutorial",
}


def categorize_video(title: str, description: str) -> str:
    """Assign a video to an SAP topic based on title and description keywords."""
    text = (title + " " + description).lower()
    scores = {}
    for topic, keywords in SAP_TOPICS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[topic] = score
    if scores:
        return max(scores, key=scores.get)
    return "Other SAP"


def extract_keywords(videos: list[dict], top_n: int = 20) -> list[tuple[str, int]]:
    """Extract top keywords from video titles."""
    word_counts = Counter()
    for v in videos:
        words = re.findall(r"[a-zA-Z0-9/]+", v["title"].lower())
        words = [w for w in words if w not in STOPWORDS and len(w) > 2]
        word_counts.update(words)
    return word_counts.most_common(top_n)


def compute_engagement(video: dict) -> float:
    """Compute engagement ratio: (likes + comments) / views."""
    views = video.get("viewCount", 0)
    if views == 0:
        return 0.0
    return (video.get("likeCount", 0) + video.get("commentCount", 0)) / views


def analyze(videos: list[dict], channels: list[dict], previous_analysis: dict | None = None) -> dict:
    """Run full analysis on collected data."""
    today = datetime.now().strftime("%Y-%m-%d")

    # Add computed fields
    for v in videos:
        v["engagementRatio"] = compute_engagement(v)
        v["topic"] = categorize_video(v["title"], v.get("description", ""))

    # Top videos by views
    top_by_views = sorted(videos, key=lambda v: v["viewCount"], reverse=True)[:10]

    # Top videos by engagement (min 100 views to filter noise)
    qualified = [v for v in videos if v["viewCount"] >= 100]
    top_by_engagement = sorted(qualified, key=lambda v: v["engagementRatio"], reverse=True)[:10]

    # Topic distribution
    topic_counts = Counter(v["topic"] for v in videos)
    topic_distribution = dict(topic_counts.most_common())

    # Engagement averages by topic
    engagement_by_topic = {}
    for topic in topic_distribution:
        topic_videos = [v for v in videos if v["topic"] == topic]
        if topic_videos:
            avg_engagement = sum(v["engagementRatio"] for v in topic_videos) / len(topic_videos)
            avg_views = sum(v["viewCount"] for v in topic_videos) / len(topic_videos)
            engagement_by_topic[topic] = {
                "avgEngagementRatio": round(avg_engagement, 4),
                "avgViews": round(avg_views),
                "videoCount": len(topic_videos),
            }

    # Channel leaderboard (by total views across their videos in this dataset)
    channel_views = Counter()
    channel_video_count = Counter()
    for v in videos:
        channel_views[v["channelTitle"]] += v["viewCount"]
        channel_video_count[v["channelTitle"]] += 1

    channel_map = {c["channelId"]: c for c in channels}
    channel_leaderboard = []
    for title, views in channel_views.most_common(10):
        # Find channel details
        ch = next((c for c in channels if c["title"] == title), {})
        channel_leaderboard.append({
            "channelTitle": title,
            "totalViewsThisPeriod": views,
            "videosThisPeriod": channel_video_count[title],
            "subscriberCount": ch.get("subscriberCount", 0),
            "totalChannelViews": ch.get("viewCount", 0),
        })

    # Trending keywords
    keywords = extract_keywords(videos, top_n=15)

    # Content gap analysis — topics with fewer videos than expected
    expected_interest = {
        "SAP Basis": 0.20, "SAP BTP": 0.18, "SAP HANA": 0.15,
        "SAP S/4HANA": 0.20, "SAP Cloud Platform": 0.08, "SAP Security": 0.08,
        "SAP Career": 0.06, "SAP Tutorial": 0.05,
    }
    total_videos = len(videos) or 1
    content_gaps = []
    for topic, expected_pct in expected_interest.items():
        actual_pct = topic_distribution.get(topic, 0) / total_videos
        gap = expected_pct - actual_pct
        if gap > 0.03:  # More than 3% underrepresented
            content_gaps.append({
                "topic": topic,
                "expectedShare": f"{expected_pct:.0%}",
                "actualShare": f"{actual_pct:.0%}",
                "gap": f"{gap:.0%}",
                "recommendation": f"Create more {topic} content — demand exceeds supply.",
            })

    # Week-over-week comparison
    weekly_comparison = None
    if previous_analysis:
        prev_total = previous_analysis.get("totalVideos", 0)
        weekly_comparison = {
            "previousPeriod": previous_analysis.get("period", "unknown"),
            "previousTotalVideos": prev_total,
            "currentTotalVideos": len(videos),
            "videoCountChange": len(videos) - prev_total,
            "previousTopTopic": previous_analysis.get("topTopic", "unknown"),
            "currentTopTopic": topic_counts.most_common(1)[0][0] if topic_counts else "unknown",
        }

    # Summary stats
    total_views = sum(v["viewCount"] for v in videos)
    avg_views = total_views / len(videos) if videos else 0
    top_topic = topic_counts.most_common(1)[0][0] if topic_counts else "N/A"

    return {
        "reportDate": today,
        "period": f"{(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')} to {today}",
        "totalVideos": len(videos),
        "totalChannels": len(channels),
        "totalViews": total_views,
        "avgViews": round(avg_views),
        "topTopic": top_topic,
        "topVideosByViews": [{
            "title": v["title"], "channelTitle": v["channelTitle"],
            "viewCount": v["viewCount"], "likeCount": v["likeCount"],
            "commentCount": v["commentCount"], "engagementRatio": round(v["engagementRatio"], 4),
        } for v in top_by_views],
        "topVideosByEngagement": [{
            "title": v["title"], "channelTitle": v["channelTitle"],
            "viewCount": v["viewCount"], "likeCount": v["likeCount"],
            "commentCount": v["commentCount"], "engagementRatio": round(v["engagementRatio"], 4),
        } for v in top_by_engagement],
        "topicDistribution": topic_distribution,
        "engagementByTopic": engagement_by_topic,
        "channelLeaderboard": channel_leaderboard,
        "trendingKeywords": [{"keyword": kw, "count": count} for kw, count in keywords],
        "contentGaps": content_gaps,
        "weeklyComparison": weekly_comparison,
    }


def main():
    parser = argparse.ArgumentParser(description="Analyze YouTube data")
    parser.add_argument("--videos", default=str(PROJECT_ROOT / ".tmp" / "video_details.json"))
    parser.add_argument("--channels", default=str(PROJECT_ROOT / ".tmp" / "channel_details.json"))
    parser.add_argument("--output", default=str(PROJECT_ROOT / ".tmp" / "analysis.json"))
    args = parser.parse_args()

    with open(args.videos) as f:
        videos = json.load(f)
    with open(args.channels) as f:
        channels = json.load(f)

    # Load previous analysis for week-over-week if it exists
    previous_path = PROJECT_ROOT / ".tmp" / "analysis_previous.json"
    previous = None
    if previous_path.exists():
        with open(previous_path) as f:
            previous = json.load(f)

    print(f"Analyzing {len(videos)} videos from {len(channels)} channels...")
    analysis = analyze(videos, channels, previous)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(analysis, f, indent=2)

    print(f"Analysis complete:")
    print(f"  Total videos: {analysis['totalVideos']}")
    print(f"  Total views: {analysis['totalViews']:,}")
    print(f"  Top topic: {analysis['topTopic']}")
    print(f"  Content gaps found: {len(analysis['contentGaps'])}")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
