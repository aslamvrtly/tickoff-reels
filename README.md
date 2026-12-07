# tickoff-reels

Automated sales/awareness reels for **TickOff** (https://tickoff.chat) on Instagram + YouTube Shorts, every second day at 19:00 IST. Free to run.

1. **Claude (scheduled task, daily)** runs `scripts/next_slot.py`; on posting days it writes `reels/<date>-<slug>/reel.json` (format, story script, product screens, caption, hashtags). See `CLAUDE.md` and `content.md`.
2. **GitHub Actions** (`.github/workflows/build-reels.yml`) on push: Gemini TTS voiceover → video rendered from `template/promo.html` with Chrome + ffmpeg (1080×1920 MP4, synced subtitles, WhatsApp chat / board / reminder screens, cartoon characters) → cover.
3. **studio.youknowwhy.co** gets MP4 + cover + caption + title via `POST /api/v1/posts` and posts to the accounts in `config.json` at `publish_at` (`ref` = reel folder, so retries never double-post).

## Setup
Repo → Settings → Secrets and variables → Actions:

| Name | Type | Value |
| --- | --- | --- |
| `GEMINI_API_KEY` | secret | Google AI Studio API key |
| `YKW_API_TOKEN` | secret | Token from studio.youknowwhy.co (API page) |
| `GEMINI_TTS_MODEL` | variable (optional) | Override the TTS model in `config.json` |

Set the TickOff Instagram + YouTube account ids from the studio in `config.json` → `accounts` (while they contain `TODO`, reels are rendered only; download them from the run's **Artifacts**).
Brand, voice, post time and cadence (`every_days`) live in `config.json`. Logo and colours come from tickoff.chat; font: Inter (OFL).

## Local test
```
pip install -r requirements.txt && python -m playwright install chromium
python scripts/check_reel.py reels/<dir>
python scripts/process_reels.py --dry reels/<dir>   # silent audio, no API calls
```
Re-run a reel: delete its `status.json` and push, or run the workflow manually.
