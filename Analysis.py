"""
analysis.py
-----------
Turns raw scraped data into the kind of insights the spec asked for:
"why are certain videos performing the way they are."

This is rule-based / statistical (not magic) — it looks at things like:
- views relative to the account's own average (outlier detection)
- posting time patterns of top vs bottom performers
- hashtag overlap between top and bottom performers
- caption length, video duration correlation with views
- engagement rate (likes+comments+shares / views)

It returns plain-English bullet points per account, ready to drop into Excel.
"""

from collections import Counter
from datetime import datetime
from statistics import mean, median


def engagement_rate(video):
    plays = video["play_count"] or 1
    return (video["like_count"] + video["comment_count"] + video["share_count"]) / plays


def analyze_account(profile, videos):
    if not videos:
        return {"profile": profile, "summary": ["No videos available to analyze."], "videos": []}

    views = [v["play_count"] for v in videos]
    avg_views = mean(views)
    med_views = median(views)
    high = max(videos, key=lambda v: v["play_count"])
    low = min(videos, key=lambda v: v["play_count"])

    for v in videos:
        v["engagement_rate"] = round(engagement_rate(v), 4)
        v["vs_account_avg_views"] = round(v["play_count"] / avg_views, 2) if avg_views else 0

    insights = []
    insights.append(
        f"Average views across {len(videos)} videos: {avg_views:,.0f} (median {med_views:,.0f})."
    )
    insights.append(
        f"Top video ({high['video_id']}) got {high['play_count']:,} views — "
        f"{high['play_count'] / avg_views:.1f}x the account average."
    )
    insights.append(
        f"Lowest video ({low['video_id']}) got {low['play_count']:,} views — "
        f"{low['play_count'] / avg_views:.2f}x the account average."
    )

    # Hashtag pattern: compare hashtags on top-quartile vs bottom-quartile videos
    sorted_by_views = sorted(videos, key=lambda v: v["play_count"], reverse=True)
    n = max(1, len(sorted_by_views) // 4)
    top_tags = Counter(t for v in sorted_by_views[:n] for t in v["hashtags"])
    bottom_tags = Counter(t for v in sorted_by_views[-n:] for t in v["hashtags"])
    distinguishing_tags = [t for t in top_tags if t not in bottom_tags]
    if distinguishing_tags:
        insights.append(
            "Hashtags appearing in top-performing videos but not in the lowest performers: "
            + ", ".join(f"#{t}" for t in distinguishing_tags[:8])
        )

    # Posting time pattern
    hours = [datetime.fromisoformat(v["create_time"]).hour for v in videos]
    top_hours = [datetime.fromisoformat(v["create_time"]).hour for v in sorted_by_views[:n]]
    if top_hours:
        common_hour = Counter(top_hours).most_common(1)[0][0]
        insights.append(
            f"Top-performing videos are most commonly posted around {common_hour:02d}:00 (UTC)."
        )

    # Duration vs views correlation (simple bucket comparison)
    durations = [(v["duration_sec"], v["play_count"]) for v in videos if v["duration_sec"]]
    if durations:
        short = [pv for d, pv in durations if d <= 15]
        long_ = [pv for d, pv in durations if d > 15]
        if short and long_:
            insights.append(
                f"Videos ≤15s average {mean(short):,.0f} views vs {mean(long_):,.0f} views for longer videos."
            )

    avg_engagement = mean(v["engagement_rate"] for v in videos)
    insights.append(f"Average engagement rate (likes+comments+shares / views): {avg_engagement:.2%}.")

    return {"profile": profile, "summary": insights, "videos": videos}


def analyze_all(scraped_results):
    return [analyze_account(r["profile"], r["videos"]) for r in scraped_results]
