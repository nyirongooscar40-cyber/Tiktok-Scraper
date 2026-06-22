# TikTok Account Analyzer

Scrapes publicly visible TikTok profile/video data and produces an Excel report
with performance insights (why certain videos do better than others).

## What this tool can and cannot do

**Can:** follower count, video view/like/comment/share counts, captions, hashtags,
post timing, engagement rates, and an automated written analysis of why top
videos outperform low ones (hashtags, timing, duration, engagement rate).

**Cannot:** follower demographics (age/gender/region). TikTok does not expose
this data publicly anywhere — not through scraping, not through the official
API, not even to most account owners in granular form. If you need real
audience demographics, that only exists inside TikTok's own Creator/Business
analytics dashboard for accounts you control, and isn't exportable via API.

## ⚠️ Before you run this at scale

This uses **TikTokApi**, an unofficial library that drives a headless browser
to read TikTok's public web pages. It does not log in, does not access private
data, and will not attempt to solve CAPTCHAs or bypass any block — if TikTok
challenges a session, the run just stops.

That said:
- Running automated requests against TikTok is against their Terms of Service,
  regardless of the tool used. Treat this as a personal research tool, not
  production infrastructure.
- TikTokApi breaks whenever TikTok changes their site — expect occasional
  maintenance (check https://github.com/davidteather/TikTokApi/issues).
- For anything beyond casual/personal use, look at TikTok's official
  **Research API** (https://developers.tiktok.com/products/research-api/),
  which is sanctioned, stable, and includes some demographic aggregates for
  approved academic/research applicants.
- The default rate limits in `config/accounts.yaml` (delays, max accounts per
  run) are there to reduce block risk — don't strip them out.

## Setup

```bash
pip install -r requirements.txt
playwright install chromium
```

You also need a `ms_token`:
1. Open tiktok.com in a normal browser, logged out, dev tools open.
2. Go to Application → Cookies → tiktok.com → copy the `msToken` value.
3. Paste it into `config/ms_token.txt` (just the raw value, no quotes).
4. Tokens expire every so often — regenerate when scraping starts failing.

## Configure

Edit `config/accounts.yaml`:
- `accounts`: list of TikTok usernames to track
- `videos_per_account`: how many recent videos to pull per account
- `rate_limit.max_accounts_per_run`: caps each run's size — set up multiple
  scheduled runs (see below) to cover a large account list without raising this

## Run

```bash
python main.py
python main.py --output reports/my_report.xlsx
```

Output lands in `output/tiktok_report_<timestamp>.xlsx` with:
- **Overview** — one row per account, top-level stats
- **Insights** — written analysis bullets per account
- **One sheet per account** — full video-level data, sorted by views

## Scheduling recurring runs (since you're tracking many accounts)

Rather than one giant run, split your account list across multiple scheduled
runs spaced out over the day/week to stay well under TikTok's radar. Two ways:

**Option A — separate config files per batch:**
```bash
python main.py --output output/batch1.xlsx  # accounts_batch1.yaml
python main.py --output output/batch2.xlsx  # accounts_batch2.yaml
```
Point `scraper.py`'s `CONFIG_PATH` at the right file, or refactor to accept a
`--config` flag if you want this cleaner.

**Option B — cron (Linux/Mac):**
```cron
# Run every day at 3am
0 3 * * * cd /path/to/tiktok_scraper && /usr/bin/python3 main.py
```

**Option C — Windows Task Scheduler:** point it at `main.py` with the working
directory set to the project folder.

Keep an eye on the logs — if you start seeing repeated failures, TikTok has
likely flagged the session; stop, wait, and rotate the `ms_token` rather than
retrying immediately.

## Project structure
```
tiktok_scraper/
├── config/
│   ├── accounts.yaml      # accounts to track + rate limit settings
│   └── ms_token.txt       # you create this (see Setup)
├── scraper.py             # pulls data from TikTok
├── analysis.py            # turns raw data into written insights
├── export.py              # writes the Excel report
├── main.py                # orchestrates the above
├── requirements.txt
└── output/                # generated reports land here
```
