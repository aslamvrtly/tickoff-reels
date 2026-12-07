"""Find reels without a status.json, then voice -> render -> post each one.

Usage: python scripts/process_reels.py [--dry] [--no-post] [reels/<dir> ...]
"""
import json, subprocess, sys, traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post import post  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def pending():
    return sorted(d for d in (ROOT / "reels").iterdir()
                  if (d / "reel.json").exists() and not (d / "status.json").exists())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry, no_post = "--dry" in sys.argv, "--no-post" in sys.argv
    dirs = [Path(a).resolve() for a in args] or pending()
    if not dirs:
        print("nothing to do"); return
    failed = False
    for d in dirs:
        print(f"=== {d.name}")
        status = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            subprocess.run([PY, str(ROOT / "scripts/tts.py"), str(d)] + (["--dry"] if dry else []), check=True)
            subprocess.run([PY, str(ROOT / "scripts/render.py"), str(d)], check=True)
            status.update({"status": "rendered"} if (no_post or dry) else post(d))
        except Exception as e:
            traceback.print_exc(); failed = True
            status.update({"status": "failed", "error": str(e)[:500]})
        if not dry:
            (d / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1))
        print(status)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
