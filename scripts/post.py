"""Schedule a rendered reel on Aslam's studio (studio.youknowwhy.co). Posting only, no AI there.

Env: YKW_API_TOKEN (required to post), POSTER_API_URL (optional override).
Usage: python scripts/post.py reels/<dir>
API: POST /api/v1/posts, multipart: video, thumbnail, accounts, at, caption, comment, title, ref.
`ref` = the reel folder name, so a re-run never posts twice (the server answers "duplicate").
"""
import json, os, subprocess, sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_URL = "https://studio.youknowwhy.co/api/v1/posts"


def build_caption(reel):
    tags = " ".join(reel.get("hashtags", []))
    return f"{reel['caption'].strip()}\n\n{tags}".strip()[:2200]


def cover_jpg(reel_dir):
    jpg = reel_dir / "thumbnail.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(reel_dir / "thumbnail.png"),
                    "-q:v", "3", str(jpg)], check=True)
    return jpg


def post(reel_dir):
    token = os.environ.get("YKW_API_TOKEN") or os.environ.get("POSTER_API_TOKEN")
    if not token:
        print("YKW_API_TOKEN not set: skipping posting"); return {"status": "rendered_only"}
    url = os.environ.get("POSTER_API_URL") or DEFAULT_URL
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    accounts = [a for a in (reel.get("accounts") or cfg["accounts"]) if "TODO" not in a]
    if not accounts:
        print("no studio accounts set in config.json: skipping posting"); return {"status": "rendered_only"}
    data = {
        "accounts": ",".join(accounts),
        "at": reel["publish_at"],
        "caption": build_caption(reel),
        "title": (reel.get("title") or "")[:100],      # YouTube Shorts title
        "ref": reel_dir.name,
    }
    if reel.get("first_comment"):
        data["comment"] = reel["first_comment"]
    for old in reel.get("replace_post_ids", []):      # cancel an older scheduled version of this reel
        base = url.rsplit("/posts", 1)[0]
        c = requests.post(f"{base}/posts/{old}/cancel", headers={"Authorization": f"Bearer {token}"}, timeout=60)
        print("cancel", old, c.status_code, c.text[:200])
    if reel.get("ref_suffix"):
        data["ref"] = f"{reel_dir.name}-{reel['ref_suffix']}"
    jpg = cover_jpg(reel_dir)
    with open(reel_dir / "reel.mp4", "rb") as v, open(jpg, "rb") as t:
        r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Idempotency-Key": data["ref"]},
                          data=data, files={"video": ("reel.mp4", v, "video/mp4"),
                                            "thumbnail": ("cover.jpg", t, "image/jpeg")}, timeout=900)
    print("studio replied", r.status_code, r.text[:500])
    if r.status_code not in (200, 201):
        raise RuntimeError(f"studio API {r.status_code}: {r.text[:300]}")
    body = r.json()
    posts = [{k: p.get(k) for k in ("id", "status", "platform", "username", "at_iso")} for p in body.get("posts", [])]
    if body.get("errors"):
        raise RuntimeError(f"some accounts refused: {body['errors']}")
    return {"status": "duplicate" if body.get("duplicate") else "scheduled", "posts": posts}


if __name__ == "__main__":
    print(post(Path(sys.argv[1])))
