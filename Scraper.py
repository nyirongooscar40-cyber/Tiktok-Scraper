"""
scraper.py
----------
Pulls publicly visible profile + video data from TikTok using the
unofficial TikTokApi library (https://github.com/davidteather/TikTokApi).

Important limits (read this before changing the config):
- TikTokApi drives a real headless browser session (Playwright) to fetch
  TikTok's own web data. It does NOT bypass logins, CAPTCHAs, or any
  private/restricted content. If TikTok challenges or blocks a session,
  this script will stop rather than try to work around it.
- TikTok does not publish follower-level demographics (age/gender/region)
  anywhere publicly. This script does not attempt to collect or fabricate
  that data. What it collects instead: follower COUNT (a public number),
  per-video view/like/comment/share counts, captions, hashtags, and post
  timestamps — everything needed for the performance analysis in
  analysis.py.
- This is an unofficial library reverse-engineering TikTok's web client.
  It WILL break when TikTok changes their site, and using it at scale is
  against TikTok's Terms of Service. Treat it as a personal research tool,
  not production infrastructure.
"""

import asyncio
import random
import logging
from datetime import datetime
from pathlib import Path

import yaml
from TikTokApi import TikTokApi

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("scraper")

CONFIG_PATH = Path(__file__).parent / "config" / "accounts.yaml"

# TikTok requires a ms_token cookie value from a real logged-out browser session.
# Get one by opening tiktok.com in your browser, dev tools -> Application -> Cookies -> msToken
# and pasting it into ms_token.txt (one line, no quotes). Tokens expire periodically.
MS_TOKEN_PATH = Path(__file__).parent / "config" / "ms_token.txt"


def load_config():
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def load_ms_token():
    if not MS_TOKEN_PATH.exists():
        raise FileNotFoundError(
            f"Missing {MS_TOKEN_PATH}. Create this file with a valid ms_token "
            "(see comment at top of scraper.py for how to get one)."
        )
    return MS_TOKEN_PATH.read_text().strip()


async def polite_pause(cfg):
    rl = cfg["rate_limit"]
    delay = random.uniform(rl["min_delay_seconds"], rl["max_delay_seconds"])
    await asyncio.sleep(delay)


async def scrape_account(api, username, videos_per_account, cfg):
    """Returns a dict with profile info + a list of video dicts. Returns None on failure/private."""
    try:
        user = api.user(username=username)
        user_data = await user.info()
    except Exception as e:
        log.warning(f"Could not fetch profile for @{username}: {e}")
        return None

    stats = user_data.get("stats", {})
    is_private = user_data.get("user", {}).get("privateAccount", False)

    if is_private and cfg["compliance"]["skip_private_accounts"]:
        log.info(f"@{username} is private — skipping per config (compliance.skip_private_accounts).")
        return None

    profile = {
        "username": username,
        "nickname": user_data.get("user", {}).get("nickname", ""),
        "follower_count": stats.get("followerCount", 0),
        "following_count": stats.get("followingCount", 0),
        "heart_count": stats.get("heartCount", 0),
        "video_count": stats.get("videoCount", 0),
        "scraped_at": datetime.utcnow().isoformat(),
    }

    videos = []
    try:
        count = 0
        async for video in user.videos(count=videos_per_account):
            v = video.as_dict
            stats_v = v.get("stats", {})
            videos.append({
                "username": username,
                "video_id": v.get("id"),
                "desc": v.get("desc", ""),
                "create_time": datetime.utcfromtimestamp(v.get("createTime", 0)).isoformat(),
                "duration_sec": v.get("video", {}).get("duration", None),
                "play_count": stats_v.get("playCount", 0),
                "like_count": stats_v.get("diggCount", 0),
                "comment_count": stats_v.get("commentCount", 0),
                "share_count": stats_v.get("shareCount", 0),
                "hashtags": [h.get("hashtagName") for h in v.get("textExtra", []) if h.get("hashtagName")],
                "url": f"https://www.tiktok.com/@{username}/video/{v.get('id')}",
            })
            count += 1
            await polite_pause(cfg)
            if count >= videos_per_account:
                break
    except Exception as e:
        log.warning(f"Error pulling videos for @{username}: {e}")

    return {"profile": profile, "videos": videos}


async def run_scrape():
    cfg = load_config()
    ms_token = load_ms_token()
    accounts = cfg["accounts"][: cfg["rate_limit"]["max_accounts_per_run"]]
    skipped = cfg["accounts"][cfg["rate_limit"]["max_accounts_per_run"]:]
    if skipped:
        log.info(
            f"{len(skipped)} account(s) skipped this run due to max_accounts_per_run "
            f"limit: {skipped}. Run again later, or raise the limit in config (not recommended)."
        )

    results = []
    async with TikTokApi() as api:
        await api.create_sessions(ms_tokens=[ms_token], num_sessions=1, sleep_after=3)

        for i, username in enumerate(accounts):
            log.info(f"Scraping @{username} ({i + 1}/{len(accounts)})...")
            data = await scrape_account(api, username, cfg["videos_per_account"], cfg)
            if data:
                results.append(data)
            if i < len(accounts) - 1:
                await asyncio.sleep(cfg["rate_limit"]["cooldown_between_accounts_seconds"])

    return results


if __name__ == "__main__":
    data = asyncio.run(run_scrape())
    log.info(f"Done. Scraped {len(data)} account(s) successfully.")
