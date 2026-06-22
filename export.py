"""
export.py
---------
Writes scraped + analyzed data to a single .xlsx workbook:
- "Overview" sheet: one row per account with key stats
- One sheet per account: video-level data + engagement rate
- "Insights" sheet: the written analysis bullet points per account
"""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF")
BODY_FONT = Font(name="Arial")
HEADER_FILL = "4472C4"


def _style_header(ws, row=1):
    from openpyxl.styles import PatternFill
    for cell in ws[row]:
        cell.font = HEADER_FONT
        cell.fill = PatternFill("solid", start_color=HEADER_FILL)
        cell.alignment = Alignment(horizontal="center")


def _autosize(ws):
    for col_cells in ws.columns:
        length = max((len(str(c.value)) if c.value is not None else 0) for c in col_cells)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(max(length + 2, 10), 60)


def export_to_excel(analyzed_results, output_path):
    wb = Workbook()

    overview = wb.active
    overview.title = "Overview"
    overview.append([
        "Username", "Nickname", "Followers", "Following", "Total Hearts",
        "Video Count", "Avg Views (this pull)", "Avg Engagement Rate", "Scraped At"
    ])
    for r in analyzed_results:
        p = r["profile"]
        vids = r["videos"]
        avg_views = sum(v["play_count"] for v in vids) / len(vids) if vids else 0
        avg_eng = sum(v["engagement_rate"] for v in vids) / len(vids) if vids else 0
        overview.append([
            p["username"], p["nickname"], p["follower_count"], p["following_count"],
            p["heart_count"], p["video_count"], round(avg_views), round(avg_eng, 4),
            p["scraped_at"],
        ])
    overview.freeze_panes = "A2"
    _style_header(overview)
    _autosize(overview)

    insights_ws = wb.create_sheet("Insights")
    insights_ws.append(["Username", "Insight"])
    for r in analyzed_results:
        for line in r["summary"]:
            insights_ws.append([r["profile"]["username"], line])
    _style_header(insights_ws)
    insights_ws.column_dimensions["B"].width = 100
    for row in insights_ws.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True)

    for r in analyzed_results:
        username = r["profile"]["username"]
        sheet_name = username[:31]  # Excel sheet name limit
        ws = wb.create_sheet(sheet_name)
        ws.append([
            "Video ID", "Posted", "Duration (s)", "Views", "Likes", "Comments",
            "Shares", "Engagement Rate", "vs Account Avg Views", "Hashtags", "URL", "Caption"
        ])
        for v in sorted(r["videos"], key=lambda x: x["play_count"], reverse=True):
            ws.append([
                v["video_id"], v["create_time"], v["duration_sec"], v["play_count"],
                v["like_count"], v["comment_count"], v["share_count"],
                v["engagement_rate"], v["vs_account_avg_views"],
                ", ".join(v["hashtags"]), v["url"], v["desc"],
            ])
        _style_header(ws)
        ws.freeze_panes = "A2"
        _autosize(ws)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def default_output_path():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return str(Path(__file__).parent / "output" / f"tiktok_report_{ts}.xlsx")
