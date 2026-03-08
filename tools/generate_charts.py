"""
Generate professional chart images from analysis data using Plotly.
Outputs PNG files to .tmp/charts/ for embedding in Google Slides.

Usage:
    python tools/generate_charts.py [--input .tmp/analysis.json] [--output-dir .tmp/charts]
"""

import argparse
import json
from pathlib import Path

import plotly.graph_objects as go
import plotly.express as px

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# SAP-inspired color palette
COLORS = [
    "#0070F2",  # SAP Blue
    "#1B90FF",  # Light Blue
    "#0B6ED0",  # Dark Blue
    "#00B4D8",  # Teal
    "#48CAE4",  # Light Teal
    "#023E8A",  # Navy
    "#0096C7",  # Cyan
    "#ADE8F4",  # Pale Blue
    "#FF6B35",  # Orange accent
    "#F77F00",  # Amber accent
]

CHART_WIDTH = 900
CHART_HEIGHT = 500
FONT_FAMILY = "Arial, sans-serif"
BG_COLOR = "white"
GRID_COLOR = "#E8E8E8"


def base_layout(**overrides) -> dict:
    """Return a base Plotly layout config."""
    layout = dict(
        font=dict(family=FONT_FAMILY, size=13, color="#333333"),
        plot_bgcolor=BG_COLOR,
        paper_bgcolor=BG_COLOR,
        margin=dict(l=60, r=30, t=60, b=60),
        width=CHART_WIDTH,
        height=CHART_HEIGHT,
    )
    layout.update(overrides)
    return layout


def chart_top_videos(analysis: dict, output_dir: Path):
    """Horizontal bar chart of top 10 videos by views."""
    videos = analysis["topVideosByViews"]
    if not videos:
        return

    titles = [v["title"][:50] + "..." if len(v["title"]) > 50 else v["title"] for v in reversed(videos)]
    views = [v["viewCount"] for v in reversed(videos)]

    fig = go.Figure(go.Bar(
        x=views, y=titles, orientation="h",
        marker_color=COLORS[0],
        text=[f"{v:,}" for v in views],
        textposition="outside",
    ))
    fig.update_layout(**base_layout(
        title="Top 10 Videos by Views",
        xaxis_title="Views",
        yaxis=dict(tickfont=dict(size=11)),
        height=550,
    ))
    fig.write_image(str(output_dir / "top_videos_bar.png"), scale=2)
    print("  Created: top_videos_bar.png")


def chart_topic_distribution(analysis: dict, output_dir: Path):
    """Pie chart of video count by SAP topic."""
    dist = analysis["topicDistribution"]
    if not dist:
        return

    labels = list(dist.keys())
    values = list(dist.values())

    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        marker=dict(colors=COLORS[:len(labels)]),
        textinfo="label+percent",
        textfont=dict(size=12),
        hole=0.3,
    ))
    fig.update_layout(**base_layout(
        title="Video Distribution by SAP Topic",
        showlegend=True,
        legend=dict(x=1.05, y=0.5),
    ))
    fig.write_image(str(output_dir / "topic_distribution_pie.png"), scale=2)
    print("  Created: topic_distribution_pie.png")


def chart_engagement_by_topic(analysis: dict, output_dir: Path):
    """Grouped bar chart of engagement ratios by topic."""
    data = analysis["engagementByTopic"]
    if not data:
        return

    topics = list(data.keys())
    ratios = [data[t]["avgEngagementRatio"] * 100 for t in topics]
    avg_views = [data[t]["avgViews"] for t in topics]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=topics, y=ratios, name="Avg Engagement %",
        marker_color=COLORS[0],
        text=[f"{r:.1f}%" for r in ratios],
        textposition="outside",
    ))
    fig.update_layout(**base_layout(
        title="Average Engagement Rate by Topic",
        yaxis_title="Engagement Rate (%)",
        xaxis=dict(tickangle=-30, tickfont=dict(size=11)),
        showlegend=False,
    ))
    fig.write_image(str(output_dir / "engagement_by_topic_bar.png"), scale=2)
    print("  Created: engagement_by_topic_bar.png")


def chart_channel_leaderboard(analysis: dict, output_dir: Path):
    """Bar chart of top 10 channels by views this period."""
    channels = analysis["channelLeaderboard"]
    if not channels:
        return

    names = [c["channelTitle"][:30] for c in reversed(channels)]
    views = [c["totalViewsThisPeriod"] for c in reversed(channels)]

    fig = go.Figure(go.Bar(
        x=views, y=names, orientation="h",
        marker_color=COLORS[3],
        text=[f"{v:,}" for v in views],
        textposition="outside",
    ))
    fig.update_layout(**base_layout(
        title="Top 10 Channels by Views (This Period)",
        xaxis_title="Total Views",
        yaxis=dict(tickfont=dict(size=11)),
        height=550,
    ))
    fig.write_image(str(output_dir / "channel_leaderboard_bar.png"), scale=2)
    print("  Created: channel_leaderboard_bar.png")


def chart_trending_keywords(analysis: dict, output_dir: Path):
    """Bar chart of top 15 trending keywords."""
    keywords = analysis["trendingKeywords"]
    if not keywords:
        return

    words = [kw["keyword"] for kw in reversed(keywords)]
    counts = [kw["count"] for kw in reversed(keywords)]

    fig = go.Figure(go.Bar(
        x=counts, y=words, orientation="h",
        marker_color=COLORS[1],
        text=[str(c) for c in counts],
        textposition="outside",
    ))
    fig.update_layout(**base_layout(
        title="Trending Keywords in Video Titles",
        xaxis_title="Frequency",
        yaxis=dict(tickfont=dict(size=11)),
        height=550,
    ))
    fig.write_image(str(output_dir / "trending_keywords_bar.png"), scale=2)
    print("  Created: trending_keywords_bar.png")


def chart_weekly_trend(analysis: dict, output_dir: Path):
    """Line chart for week-over-week comparison (if data available)."""
    comp = analysis.get("weeklyComparison")
    if not comp:
        print("  Skipped: weekly_trend_line.png (no previous week data)")
        return

    weeks = [comp["previousPeriod"], analysis["period"]]
    video_counts = [comp["previousTotalVideos"], comp["currentTotalVideos"]]

    fig = go.Figure(go.Scatter(
        x=weeks, y=video_counts,
        mode="lines+markers+text",
        line=dict(color=COLORS[0], width=3),
        marker=dict(size=12),
        text=[str(v) for v in video_counts],
        textposition="top center",
    ))
    fig.update_layout(**base_layout(
        title="Week-over-Week: Total Videos Published",
        yaxis_title="Number of Videos",
    ))
    fig.write_image(str(output_dir / "weekly_trend_line.png"), scale=2)
    print("  Created: weekly_trend_line.png")


def main():
    parser = argparse.ArgumentParser(description="Generate charts from analysis data")
    parser.add_argument("--input", default=str(PROJECT_ROOT / ".tmp" / "analysis.json"))
    parser.add_argument("--output-dir", default=str(PROJECT_ROOT / ".tmp" / "charts"))
    args = parser.parse_args()

    with open(args.input) as f:
        analysis = json.load(f)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Generating charts...")
    chart_top_videos(analysis, output_dir)
    chart_topic_distribution(analysis, output_dir)
    chart_engagement_by_topic(analysis, output_dir)
    chart_channel_leaderboard(analysis, output_dir)
    chart_trending_keywords(analysis, output_dir)
    chart_weekly_trend(analysis, output_dir)
    print(f"Charts saved to: {output_dir}")


if __name__ == "__main__":
    main()
