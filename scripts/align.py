"""Word-level alignment of the voiceover with the script (free, local: faster-whisper on CPU).

align(wav_path, lines) -> per scene, a list of (start, end) seconds for every script word, or None if it fails.
Script words are matched to the recognised words in order (difflib); words it can't match
(numbers written as words, "TickOff" heard as "tick off"…) are interpolated between their neighbours.
"""
import difflib, re


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def align(wav_path, lines, voice_len):
    try:
        from faster_whisper import WhisperModel
    except Exception as e:
        print("align: faster-whisper not available:", e); return None
    try:
        model = WhisperModel("base.en", device="cpu", compute_type="int8")
        import subprocess, numpy as np            # decode with ffmpeg (avoids PyAV version clashes)
        pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav_path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
        segs, _ = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=False, beam_size=5)
        hyp = [(norm(w.word), w.start, w.end) for s in segs for w in (s.words or []) if norm(w.word)]
    except Exception as e:
        print("align: transcription failed:", e); return None
    ref = [(norm(w) or "\x00", si) for si, l in enumerate(lines) for w in l.split()]   # one entry per subtitle word
    if not hyp or not ref:
        return None
    sm = difflib.SequenceMatcher(a=[r[0] for r in ref], b=[h[0] for h in hyp], autojunk=False)
    t = [None] * len(ref)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            t[a + k] = (hyp[b + k][1], hyp[b + k][2])
    matched = sum(x is not None for x in t)
    print(f"align: matched {matched}/{len(ref)} words")
    if matched < 0.5 * len(ref):
        return None
    # interpolate unmatched words between the nearest matched neighbours
    known = [i for i, x in enumerate(t) if x]
    for i in range(len(t)):
        if t[i]:
            continue
        lo = max([k for k in known if k < i], default=None)
        hi = min([k for k in known if k > i], default=None)
        a = t[lo][1] if lo is not None else 0.0
        b = t[hi][0] if hi is not None else voice_len
        ia = lo if lo is not None else -1
        ib = hi if hi is not None else len(t)
        span = max(0.0, b - a) / (ib - ia - 1)          # share the gap between the unmatched words
        t[i] = (a + span * (i - ia - 1), a + span * (i - ia))
    out = [[] for _ in lines]
    for (w, si), x in zip(ref, t):
        out[si].append((round(max(0.0, x[0]), 3), round(min(voice_len, x[1]), 3)))
    return out
