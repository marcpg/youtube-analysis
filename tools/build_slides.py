"""
Build a professional Google Slides deck from analysis data and chart images.
Uses Google Slides API + Drive API (for uploading chart images).

Usage:
    python tools/build_slides.py [--analysis .tmp/analysis.json] [--charts-dir .tmp/charts] [--output .tmp/slides_id.txt]
"""

import argparse
import json
import sys
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Add tools dir to path for google_auth import
sys.path.insert(0, str(Path(__file__).resolve().parent))
from google_auth import get_credentials

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Slide dimensions in EMU (English Metric Units). 1 inch = 914400 EMU.
EMU_INCH = 914400
SLIDE_WIDTH = 10 * EMU_INCH   # 10 inches
SLIDE_HEIGHT = int(5.625 * EMU_INCH)  # 5.625 inches (16:9)

# Colors
BLUE = {"red": 0.0, "green": 0.44, "blue": 0.95}       # #0070F2
DARK_BLUE = {"red": 0.10, "green": 0.14, "blue": 0.49}  # #1a237e
WHITE = {"red": 1.0, "green": 1.0, "blue": 1.0}
DARK_GRAY = {"red": 0.2, "green": 0.2, "blue": 0.2}
LIGHT_GRAY = {"red": 0.95, "green": 0.95, "blue": 0.95}


def upload_image_to_drive(drive_service, image_path: str) -> str:
    """Upload an image to Drive and return its public URL."""
    file_metadata = {"name": Path(image_path).name, "mimeType": "image/png"}
    media = MediaFileUpload(image_path, mimetype="image/png")
    uploaded = drive_service.files().create(
        body=file_metadata, media_body=media, fields="id,webContentLink"
    ).execute()
    file_id = uploaded["id"]
    # Make file publicly readable so Slides can embed it
    drive_service.permissions().create(
        fileId=file_id,
        body={"role": "reader", "type": "anyone"},
    ).execute()
    return f"https://drive.google.com/uc?id={file_id}"


def create_text_box(page_id: str, text: str, left: int, top: int,
                    width: int, height: int, font_size: int = 14,
                    bold: bool = False, color: dict = None) -> list:
    """Generate requests to create a text box on a slide."""
    obj_id = f"txt_{page_id}_{left}_{top}"
    color = color or DARK_GRAY
    return [
        {
            "createShape": {
                "objectId": obj_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": page_id,
                    "size": {"width": {"magnitude": width, "unit": "EMU"},
                             "height": {"magnitude": height, "unit": "EMU"}},
                    "transform": {
                        "scaleX": 1, "scaleY": 1,
                        "translateX": left, "translateY": top,
                        "unit": "EMU",
                    },
                },
            }
        },
        {
            "insertText": {
                "objectId": obj_id,
                "text": text,
                "insertionIndex": 0,
            }
        },
        {
            "updateTextStyle": {
                "objectId": obj_id,
                "style": {
                    "fontSize": {"magnitude": font_size, "unit": "PT"},
                    "fontFamily": "Roboto" if bold else "Open Sans",
                    "bold": bold,
                    "foregroundColor": {"opaqueColor": {"rgbColor": color}},
                },
                "textRange": {"type": "ALL"},
                "fields": "fontSize,fontFamily,bold,foregroundColor",
            }
        },
    ]


def create_accent_bar(page_id: str) -> list:
    """Create a thin blue accent bar at the top of a slide."""
    bar_id = f"bar_{page_id}"
    return [{
        "createShape": {
            "objectId": bar_id,
            "shapeType": "RECTANGLE",
            "elementProperties": {
                "pageObjectId": page_id,
                "size": {"width": {"magnitude": SLIDE_WIDTH, "unit": "EMU"},
                         "height": {"magnitude": int(0.08 * EMU_INCH), "unit": "EMU"}},
                "transform": {"scaleX": 1, "scaleY": 1, "translateX": 0, "translateY": 0, "unit": "EMU"},
            },
        }
    }, {
        "updateShapeProperties": {
            "objectId": bar_id,
            "shapeProperties": {
                "shapeBackgroundFill": {
                    "solidFill": {"color": {"rgbColor": BLUE}}
                },
                "outline": {"outlineFill": {"solidFill": {"color": {"rgbColor": BLUE}}}},
            },
            "fields": "shapeBackgroundFill,outline",
        }
    }]


def create_image_on_slide(page_id: str, image_url: str,
                          left: int, top: int, width: int, height: int) -> list:
    """Create an image element on a slide."""
    img_id = f"img_{page_id}_{left}"
    return [{
        "createImage": {
            "objectId": img_id,
            "url": image_url,
            "elementProperties": {
                "pageObjectId": page_id,
                "size": {"width": {"magnitude": width, "unit": "EMU"},
                         "height": {"magnitude": height, "unit": "EMU"}},
                "transform": {
                    "scaleX": 1, "scaleY": 1,
                    "translateX": left, "translateY": top,
                    "unit": "EMU",
                },
            },
        }
    }]


def build_presentation(analysis: dict, charts_dir: Path) -> str:
    """Create the full Google Slides presentation. Returns the presentation URL."""
    creds = get_credentials()
    slides_service = build("slides", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    # Upload chart images to Drive
    print("Uploading chart images to Drive...")
    chart_urls = {}
    for png_file in charts_dir.glob("*.png"):
        url = upload_image_to_drive(drive_service, str(png_file))
        chart_urls[png_file.stem] = url
        print(f"  Uploaded: {png_file.name}")

    # Create blank presentation
    title = f"SAP YouTube Trends — Week of {analysis['reportDate']}"
    pres = slides_service.presentations().create(body={"title": title}).execute()
    pres_id = pres["presentationId"]
    print(f"Created presentation: {pres_id}")

    # The first slide is created automatically — we'll use it as title slide
    first_slide_id = pres["slides"][0]["objectId"]

    # Build all slides via batch update
    requests = []

    # --- Slide 1: Title (using existing first slide) ---
    requests.extend(create_accent_bar(first_slide_id))
    requests.extend(create_text_box(
        first_slide_id, title,
        left=int(0.8 * EMU_INCH), top=int(1.8 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(1 * EMU_INCH),
        font_size=32, bold=True, color=DARK_BLUE,
    ))
    requests.extend(create_text_box(
        first_slide_id, "Weekly Content Intelligence Report",
        left=int(0.8 * EMU_INCH), top=int(2.8 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.5 * EMU_INCH),
        font_size=18, color=DARK_GRAY,
    ))
    requests.extend(create_text_box(
        first_slide_id, f"Period: {analysis['period']}",
        left=int(0.8 * EMU_INCH), top=int(3.5 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.4 * EMU_INCH),
        font_size=14, color=DARK_GRAY,
    ))

    # Helper to create a new slide and return its ID
    slide_ids = []

    def new_slide(layout="BLANK"):
        sid = f"slide_{len(slide_ids) + 2}"
        slide_ids.append(sid)
        requests.append({
            "createSlide": {
                "objectId": sid,
                "slideLayoutReference": {"predefinedLayout": layout},
            }
        })
        return sid

    # --- Slide 2: Executive Summary ---
    s2 = new_slide()
    requests.extend(create_accent_bar(s2))
    requests.extend(create_text_box(
        s2, "Executive Summary",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    summary_lines = [
        f"Total videos analyzed: {analysis['totalVideos']} from {analysis['totalChannels']} channels",
        f"Total views across all videos: {analysis['totalViews']:,}",
        f"Average views per video: {analysis['avgViews']:,}",
        f"Top trending topic: {analysis['topTopic']}",
    ]
    if analysis.get("contentGaps"):
        summary_lines.append(f"Content gaps identified: {len(analysis['contentGaps'])} topics underserved")
    requests.extend(create_text_box(
        s2, "\n".join(f"• {line}" for line in summary_lines),
        left=int(0.8 * EMU_INCH), top=int(1.2 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(3.5 * EMU_INCH),
        font_size=16,
    ))

    # --- Slide 3: Top Videos by Views ---
    s3 = new_slide()
    requests.extend(create_accent_bar(s3))
    requests.extend(create_text_box(
        s3, "Top Videos by Views",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    video_lines = []
    for i, v in enumerate(analysis["topVideosByViews"][:10], 1):
        title_short = v["title"][:55] + "..." if len(v["title"]) > 55 else v["title"]
        video_lines.append(f"{i}. {title_short}\n   {v['channelTitle']} | {v['viewCount']:,} views | {v['likeCount']:,} likes")
    requests.extend(create_text_box(
        s3, "\n".join(video_lines),
        left=int(0.5 * EMU_INCH), top=int(1.1 * EMU_INCH),
        width=int(9 * EMU_INCH), height=int(4.2 * EMU_INCH),
        font_size=11,
    ))

    # --- Slide 4: Top Videos by Engagement (chart) ---
    s4 = new_slide()
    requests.extend(create_accent_bar(s4))
    requests.extend(create_text_box(
        s4, "Top Videos by Engagement Rate",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "top_videos_bar" in chart_urls:
        requests.extend(create_image_on_slide(
            s4, chart_urls["top_videos_bar"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))

    # --- Slide 5: Topic Distribution (pie chart) ---
    s5 = new_slide()
    requests.extend(create_accent_bar(s5))
    requests.extend(create_text_box(
        s5, "Content Distribution by SAP Topic",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "topic_distribution_pie" in chart_urls:
        requests.extend(create_image_on_slide(
            s5, chart_urls["topic_distribution_pie"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))

    # --- Slide 6: Engagement by Topic (bar chart) ---
    s6 = new_slide()
    requests.extend(create_accent_bar(s6))
    requests.extend(create_text_box(
        s6, "Engagement Rate by Topic",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "engagement_by_topic_bar" in chart_urls:
        requests.extend(create_image_on_slide(
            s6, chart_urls["engagement_by_topic_bar"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))

    # --- Slide 7: Channel Leaderboard ---
    s7 = new_slide()
    requests.extend(create_accent_bar(s7))
    requests.extend(create_text_box(
        s7, "Top Channels This Week",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "channel_leaderboard_bar" in chart_urls:
        requests.extend(create_image_on_slide(
            s7, chart_urls["channel_leaderboard_bar"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))

    # --- Slide 8: Trending Keywords ---
    s8 = new_slide()
    requests.extend(create_accent_bar(s8))
    requests.extend(create_text_box(
        s8, "Trending Keywords This Week",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "trending_keywords_bar" in chart_urls:
        requests.extend(create_image_on_slide(
            s8, chart_urls["trending_keywords_bar"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))

    # --- Slide 9: Content Gaps ---
    s9 = new_slide()
    requests.extend(create_accent_bar(s9))
    requests.extend(create_text_box(
        s9, "Content Gap Analysis",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    gaps = analysis.get("contentGaps", [])
    if gaps:
        gap_lines = []
        for g in gaps:
            gap_lines.append(f"• {g['topic']}: Expected {g['expectedShare']} of content, "
                           f"actual {g['actualShare']} (gap: {g['gap']})")
            gap_lines.append(f"  → {g['recommendation']}")
        gap_text = "\n".join(gap_lines)
    else:
        gap_text = "No significant content gaps detected this week. Content supply aligns well with expected demand across all SAP topics."
    requests.extend(create_text_box(
        s9, gap_text,
        left=int(0.8 * EMU_INCH), top=int(1.2 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(3.8 * EMU_INCH),
        font_size=14,
    ))

    # --- Slide 10: Week-over-Week Trends ---
    s10 = new_slide()
    requests.extend(create_accent_bar(s10))
    requests.extend(create_text_box(
        s10, "Week-over-Week Trends",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    if "weekly_trend_line" in chart_urls:
        requests.extend(create_image_on_slide(
            s10, chart_urls["weekly_trend_line"],
            left=int(0.5 * EMU_INCH), top=int(1.0 * EMU_INCH),
            width=int(9 * EMU_INCH), height=int(4.3 * EMU_INCH),
        ))
    else:
        requests.extend(create_text_box(
            s10, "Baseline week — week-over-week trend data will be available from the next report.",
            left=int(0.8 * EMU_INCH), top=int(2.2 * EMU_INCH),
            width=int(8.4 * EMU_INCH), height=int(1 * EMU_INCH),
            font_size=16,
        ))

    # --- Slide 11: Key Takeaways ---
    s11 = new_slide()
    requests.extend(create_accent_bar(s11))
    requests.extend(create_text_box(
        s11, "Key Takeaways",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    takeaways = []
    if analysis["topVideosByViews"]:
        top = analysis["topVideosByViews"][0]
        takeaways.append(f"The top video this week gained {top['viewCount']:,} views: \"{top['title'][:60]}\"")
    takeaways.append(f"{analysis['topTopic']} continues to dominate with the most published content")
    if analysis.get("contentGaps"):
        gap_topics = ", ".join(g["topic"] for g in analysis["contentGaps"][:3])
        takeaways.append(f"Content opportunity: {gap_topics} are underserved relative to audience interest")
    if analysis.get("engagementByTopic"):
        best = max(analysis["engagementByTopic"].items(), key=lambda x: x[1]["avgEngagementRatio"])
        takeaways.append(f"{best[0]} has the highest engagement rate at {best[1]['avgEngagementRatio']*100:.1f}%")
    takeaways.append(f"{analysis['totalVideos']} videos published across {analysis['totalChannels']} channels this week")

    requests.extend(create_text_box(
        s11, "\n\n".join(f"• {t}" for t in takeaways),
        left=int(0.8 * EMU_INCH), top=int(1.2 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(3.8 * EMU_INCH),
        font_size=15,
    ))

    # --- Slide 12: Methodology ---
    s12 = new_slide()
    requests.extend(create_accent_bar(s12))
    requests.extend(create_text_box(
        s12, "Methodology",
        left=int(0.8 * EMU_INCH), top=int(0.3 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(0.6 * EMU_INCH),
        font_size=28, bold=True, color=DARK_BLUE,
    ))
    method_text = (
        f"Data source: YouTube Data API v3\n"
        f"Report period: {analysis['period']}\n"
        f"Search queries: SAP Basis, SAP BTP, SAP HANA, SAP S/4HANA, SAP Cloud Platform\n"
        f"Videos analyzed: {analysis['totalVideos']}\n"
        f"Channels analyzed: {analysis['totalChannels']}\n"
        f"Engagement ratio = (likes + comments) / views\n\n"
        f"Generated automatically by SAP YouTube Analysis Pipeline"
    )
    requests.extend(create_text_box(
        s12, method_text,
        left=int(0.8 * EMU_INCH), top=int(1.2 * EMU_INCH),
        width=int(8.4 * EMU_INCH), height=int(3.5 * EMU_INCH),
        font_size=13,
    ))

    # Execute all batch updates
    print(f"Building {len(slide_ids) + 1} slides...")
    slides_service.presentations().batchUpdate(
        presentationId=pres_id,
        body={"requests": requests},
    ).execute()

    url = f"https://docs.google.com/presentation/d/{pres_id}/edit"
    print(f"Presentation ready: {url}")
    return pres_id, url


def main():
    parser = argparse.ArgumentParser(description="Build Google Slides presentation")
    parser.add_argument("--analysis", default=str(PROJECT_ROOT / ".tmp" / "analysis.json"))
    parser.add_argument("--charts-dir", default=str(PROJECT_ROOT / ".tmp" / "charts"))
    parser.add_argument("--output", default=str(PROJECT_ROOT / ".tmp" / "slides_id.txt"))
    args = parser.parse_args()

    with open(args.analysis) as f:
        analysis = json.load(f)

    pres_id, url = build_presentation(analysis, Path(args.charts_dir))

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(f"{pres_id}\n{url}\n")

    print(f"Presentation ID saved to: {output_path}")


if __name__ == "__main__":
    main()
