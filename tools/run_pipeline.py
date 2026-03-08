"""
Master orchestrator — runs the YouTube analysis data pipeline (Steps 1-5).
After this completes, the agent uses the canvas-design skill to create the
branded PDF report (Step 6), then runs send_email.py (Step 7).

Usage:
    python tools/run_pipeline.py [--days-back 7] [--dry-run]
"""

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = PROJECT_ROOT / "tools"
TMP_DIR = PROJECT_ROOT / ".tmp"
PYTHON = sys.executable


def run_tool(script: str, args: list[str] = None, description: str = "") -> bool:
    """Run a tool script and return True on success."""
    cmd = [PYTHON, str(TOOLS_DIR / script)] + (args or [])
    print(f"\n{'='*60}")
    print(f"STEP: {description or script}")
    print(f"{'='*60}")

    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))

    if result.returncode != 0:
        print(f"FAILED: {script} exited with code {result.returncode}")
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Run YouTube analysis data pipeline (Steps 1-5)")
    parser.add_argument("--days-back", type=int, default=7,
                        help="Days of data to collect (default: 7)")
    parser.add_argument("--max-results", type=int, default=50,
                        help="Max results per search query (default: 50)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Only collect and analyze data, skip chart generation")
    args = parser.parse_args()

    TMP_DIR.mkdir(parents=True, exist_ok=True)

    start_time = datetime.now()
    print(f"SAP YouTube Analysis Pipeline")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Days back: {args.days_back} | Dry run: {args.dry_run}")

    # Step 1: Search YouTube
    if not run_tool("youtube_search.py", [
        "--days-back", str(args.days_back),
        "--max-results", str(args.max_results),
    ], "Search YouTube for SAP videos"):
        sys.exit(1)

    # Verify search results exist
    search_file = TMP_DIR / "search_results.json"
    if not search_file.exists():
        print("ERROR: Search results file not created")
        sys.exit(1)

    with open(search_file) as f:
        search_results = json.load(f)
    if not search_results:
        print("WARNING: No videos found. Report will be empty.")

    # Step 2: Fetch video details
    if not run_tool("youtube_video_details.py", [],
                    "Fetch video statistics"):
        sys.exit(1)

    # Step 3: Fetch channel details
    if not run_tool("youtube_channel_details.py", [],
                    "Fetch channel statistics"):
        sys.exit(1)

    # Step 4: Analyze data
    if not run_tool("analyze_data.py", [],
                    "Analyze collected data"):
        sys.exit(1)

    if args.dry_run:
        print("\n" + "="*60)
        print("DRY RUN COMPLETE — skipping charts and PDF generation")
        print(f"Analysis saved to: {TMP_DIR / 'analysis.json'}")
        print("="*60)
        return

    # Step 5: Generate charts
    if not run_tool("generate_charts.py", [],
                    "Generate chart images"):
        sys.exit(1)

    # Archive current analysis for next week's comparison
    analysis_file = TMP_DIR / "analysis.json"
    previous_file = TMP_DIR / "analysis_previous.json"
    if analysis_file.exists():
        shutil.copy2(analysis_file, previous_file)
        print(f"\nArchived analysis for week-over-week comparison")

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    print(f"\n{'='*60}")
    print(f"DATA PIPELINE COMPLETE (Steps 1-5)")
    print(f"Duration: {duration:.1f} seconds")
    print(f"Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    print(f"\nNext steps:")
    print(f"  Step 6: Use canvas-design skill to create .tmp/report.pdf")
    print(f"  Step 7: python tools/send_email.py")


if __name__ == "__main__":
    main()
