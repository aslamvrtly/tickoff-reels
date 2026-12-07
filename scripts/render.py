"""Render reels/<dir> -> reel.mp4 + thumbnail.png using the HTML template.

Needs voice.wav + timings.json from tts.py. Usage: python scripts/render.py reels/<dir>
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS = int(os.environ.get("REEL_FPS", "30"))


def launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        exe = os.environ.get("CHROME_PATH") or shutil.which("google-chrome") or shutil.which("chromium")
        return p.chromium.launch(executable_path=exe)


def mix_audio(reel_dir, cuts, total):
    """Voice + a soft whoosh at every scene change + optional assets/music.mp3 (quiet, looped)."""
    out = reel_dir / "mix.wav"
    inputs = ["-i", str(reel_dir / "voice.wav")]
    parts, labels = [], ["[0:a]"]
    n = len(cuts)
    if n:
        inputs += ["-f", "lavfi", "-t", "0.45", "-i", "anoisesrc=c=pink:r=24000:a=0.5"]
        parts.append("[1:a]highpass=f=700,lowpass=f=6000,afade=t=in:d=0.18,afade=t=out:st=0.18:d=0.27,"
                     f"volume=0.35,asplit={n}" + "".join(f"[w{i}]" for i in range(n)))
        for i, c in enumerate(cuts):
            ms = max(0, int((c - 0.2) * 1000))
            parts.append(f"[w{i}]adelay={ms}|{ms}[d{i}]"); labels.append(f"[d{i}]")
    music = ROOT / "assets" / "music.mp3"
    if music.exists():
        idx = 2 if n else 1
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        parts.append(f"[{idx}:a]volume=0.12,afade=t=out:st={max(0, total - 1.5)}:d=1.5[m]"); labels.append("[m]")
    parts.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first[a]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
                    "-filter_complex", ";".join(parts), "-map", "[a]", "-t", str(total), str(out)], check=True)
    return out


def main():
    reel_dir = Path(sys.argv[1]).resolve()
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    tim = json.loads((reel_dir / "timings.json").read_text())
    data = {"reel": reel, "timings": tim["scenes"], "total": tim["total"], "brand": cfg["brand"],
            "amp": tim.get("amp", []), "words": tim.get("words"), "amp_fps": tim.get("amp_fps", 30), "end_card": tim.get("end_card", 0)}
    total = tim["total"]; frames = int(total * FPS)

    with sync_playwright() as p:
        browser = launch(p)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.add_init_script("window.REEL = " + json.dumps(data, ensure_ascii=False) + ";")
        tpl = reel.get("template") or cfg.get("template", "promo")
        page.goto((ROOT / "template" / f"{tpl}.html").as_uri())
        page.evaluate("document.fonts.ready")

        # thumbnail
        page.evaluate("renderThumb()")
        page.screenshot(path=str(reel_dir / "thumbnail.png"))
        page.reload(); page.evaluate("document.fonts.ready")

        out = reel_dir / "reel.mp4"
        # keep the file under ~4.5 MB (studio uploads above 5 MB are refused)
        vk = max(350, min(900, int(4.5 * 8 * 1000 / total) - 110))
        audio = mix_audio(reel_dir, [s["start"] for s in tim["scenes"]][1:], total)
        ff = subprocess.Popen([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
            "-i", str(audio),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", f"{vk}k", "-bufsize", f"{vk*2}k", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(out)],
            stdin=subprocess.PIPE)
        for i in range(frames):
            page.evaluate(f"renderAt({i / FPS:.4f})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=92))
            if i % (FPS * 5) == 0:
                print(f"frame {i}/{frames}", flush=True)
        ff.stdin.close(); ff.wait()
        browser.close()
    if ff.returncode:
        sys.exit("ffmpeg failed")
    print("wrote", out)


if __name__ == "__main__":
    main()
