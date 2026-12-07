"""Voiceover: Gemini TTS -> voice.wav + timings.json (start/end of each scene).

Usage: python scripts/tts.py reels/<dir> [--dry]
--dry makes a silent track sized to the text (for local tests, no API call).
"""
import array, base64, json, math, os, re, subprocess, sys, time, wave
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
LEAD, TAIL = 0.4, 0.6          # seconds of silence before the voice / after it
END_CARD = 2.2                 # branded end card after the voice
RATE = 24000                   # Gemini TTS returns 24 kHz, 16-bit mono PCM


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def gemini_tts(text, style, voice, model, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    prompt = (f"Read the following English text aloud, in a natural Indian-English friendly voice. Voice style: {style}. "
              "Say 'TickOff' as 'tick-off'. Pause briefly at the end of each line.\n\n" + text)
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    for attempt in range(6):
        r = requests.post(url, params={"key": key}, json=body, timeout=180)
        if r.status_code in (429, 500, 503):
            wait = 20 * (attempt + 1)
            print(f"Gemini TTS {r.status_code}, retrying in {wait}s"); time.sleep(wait); continue
        r.raise_for_status()
        part = r.json()["candidates"][0]["content"]["parts"][0]
        return base64.b64decode(part["inlineData"]["data"])
    raise RuntimeError("Gemini TTS failed after retries")


AMP_FPS = 30


def envelope(pcm):
    """Loudness per video frame, 0..1, for the mascot's lip-sync."""
    a = array.array("h"); a.frombytes(pcm)
    step = RATE // AMP_FPS; vals = []
    for i in range(0, len(a), step):
        chunk = a[i:i + step]
        vals.append(math.sqrt(sum(x * x for x in chunk[::4]) / max(1, len(chunk[::4]))))
    peak = sorted(vals)[int(len(vals) * 0.97)] or 1
    return [round(min(1.0, v / peak), 2) for v in vals]


def fake_envelope(total, timings):
    """Dry runs have no voice: imitate syllables so the mascot still talks."""
    out = []
    for i in range(int(total * AMP_FPS) + 1):
        t = i / AMP_FPS
        talking = any(s["start"] + 0.2 < t < s["end"] - 0.3 for s in timings)
        out.append(round(abs(math.sin(t * 11)) * (0.5 + 0.5 * abs(math.sin(t * 2.3))), 2) if talking else 0)
    return out


def silence_boundaries(wav_path):
    """Return list of (silence_start, silence_end) found by ffmpeg."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af",
                          "silencedetect=noise=-35dB:d=0.22", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(starts, ends))


def main():
    reel_dir = Path(sys.argv[1]); dry = "--dry" in sys.argv
    cfg = load_config(); reel = json.loads((reel_dir / "reel.json").read_text(encoding="utf-8"))
    lines = [s["voiceover"].strip() for s in reel["scenes"]]
    chars = [max(1, len(l)) for l in lines]

    if dry:
        voice_len = sum(chars) * 0.075
        pcm = b"\x00\x00" * int(voice_len * RATE)
    else:
        v = cfg["voice"]
        pcm = gemini_tts("\n".join(lines), reel.get("voice_style") or v["style"],
                         reel.get("voice") or v["name"], os.environ.get("GEMINI_TTS_MODEL") or v["model"],
                         os.environ["GEMINI_API_KEY"])
    pad = lambda s: b"\x00\x00" * int(s * RATE)
    raw_path = reel_dir / "voice_raw.wav"
    with wave.open(str(raw_path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)
    voice_len = len(pcm) / 2 / RATE

    # Scene boundaries: word-level alignment (faster-whisper), else the N-1 longest pauses, else text length.
    n = len(lines); cuts = None; words = None
    if not dry:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from align import align
        words = align(raw_path, lines, voice_len)
        if words and all(words):
            cuts = [(words[i - 1][-1][1] + words[i][0][0]) / 2 for i in range(1, n)]
            if any(b <= a for a, b in zip([0.0] + cuts, cuts + [voice_len])):
                print("align: scene order broken, falling back"); cuts = None; words = None
        else:
            words = None
    if cuts is None and not dry and n > 1:
        sil = [(a, b) for a, b in silence_boundaries(raw_path) if 0.3 < a < voice_len - 0.3]
        if len(sil) >= n - 1:
            longest = sorted(sorted(sil, key=lambda x: x[1] - x[0], reverse=True)[:n - 1])
            cuts = [(a + b) / 2 for a, b in longest]
    if cuts is None:
        total = sum(chars); acc = 0; cuts = []
        for c in chars[:-1]:
            acc += c; cuts.append(voice_len * acc / total)
    edges = [0.0] + cuts + [voice_len]
    timings = [{"start": round(LEAD + edges[i], 3), "end": round(LEAD + edges[i + 1], 3)} for i in range(n)]
    timings[0]["start"] = 0.0
    total = round(LEAD + voice_len + TAIL + END_CARD, 3)
    timings[-1]["end"] = round(LEAD + voice_len + TAIL, 3)

    with wave.open(str(reel_dir / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(pad(LEAD) + pcm + pad(TAIL + END_CARD))
    raw_path.unlink()
    full = pad(LEAD) + pcm + pad(TAIL + END_CARD)
    amp = envelope(full) if not dry else fake_envelope(total, timings)
    (reel_dir / "timings.json").write_text(json.dumps(
        {"total": total, "end_card": END_CARD, "scenes": timings, "amp_fps": AMP_FPS, "amp": amp,
         "words": [[[round(LEAD + a, 3), round(LEAD + b, 3)] for a, b in sc] for sc in words] if words else None}))
    print(f"voice {voice_len:.1f}s, total {total:.1f}s, {n} scenes, word sync: {'yes' if words else 'no'}")
    for i, tm in enumerate(timings):
        print(f"  scene {i}: {tm['start']:6.2f}-{tm['end']:6.2f}  {lines[i][:60]}")


if __name__ == "__main__":
    main()
