"""Print the publish time for the next TickOff reel, or NONE if the next slot is already covered.

Posts go out every `every_days` days (alternate days) at `post_time` IST. The next slot is the last
reel's publish date + every_days (or tomorrow if there are no reels / the gap has lapsed).
Prints NONE when that slot is more than 1 day away (a reel already covers tomorrow): nothing to do today.
Usage: python3 scripts/next_slot.py [--today YYYY-MM-DD]
"""
import json, sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "config.json").read_text())
every = int(cfg.get("every_days", 2))
today = date.fromisoformat(sys.argv[sys.argv.index("--today") + 1]) if "--today" in sys.argv else \
    datetime.now().astimezone().astimezone(datetime.fromisoformat(f"2000-01-01T00:00{cfg['timezone_offset']}").tzinfo).date()
last = None
for f in (ROOT / "reels").glob("*/reel.json"):
    d = datetime.fromisoformat(json.loads(f.read_text())["publish_at"]).date()
    last = d if last is None or d > last else last
nxt = max(today + timedelta(days=1), last + timedelta(days=every)) if last else today + timedelta(days=1)
if (nxt - today).days > 1:
    print("NONE", f"(last reel {last}, next slot {nxt})")
else:
    print(f"{nxt.isoformat()}T{cfg['post_time']}:00{cfg['timezone_offset']}")
