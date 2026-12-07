"""Validate a TickOff reel.json before pushing. Usage: python3 scripts/check_reel.py reels/<dir>"""
import json, re, sys
from datetime import datetime
from pathlib import Path

FORMATS = {"mini-story", "pov", "demo", "voice-note", "persona", "before-after", "myth-buster", "tip",
           "feature", "offer", "objection", "challenge", "series"}
FUNNEL = {"awareness", "consideration", "conversion"}
BGS = {"cream", "desk", "shop", "city", "village", "mountains", "forest", "snow", "desert", "sea", "room", "space", "plain"}
CAMS = {"zoom-in", "zoom-out", "pan-left", "pan-right", "pan-up", "pan-down", "static"}
# Things the reel must never claim (no fake social proof, no WhatsApp affiliation).
BANNED = [r"\b\d[\d,.]*\s*(k|K|\+)?\s*(users|customers|people use|downloads|reviews)\b", r"\bofficial whatsapp\b",
          r"\b(made|built|approved|endorsed) by (whatsapp|meta)\b", r"\b#1\b", r"\bnumber one\b", r"\bbest task (app|manager)\b",
          r"\bfree forever\b", r"\blifetime free\b", r"\bguarantee"]


def check(d):
    errs = []
    try:
        r = json.loads((Path(d) / "reel.json").read_text(encoding="utf-8"))
    except Exception as e:
        return [f"reel.json unreadable: {e}"]
    for k in ("title", "publish_at", "format", "funnel", "hook_type", "scenes", "caption", "hashtags", "thumbnail",
              "why_this_reel", "explain_en", "claims_check", "compliance"):
        if k not in r or r[k] in ("", [], {}): errs.append(f"missing '{k}'")
    try:
        if datetime.fromisoformat(r.get("publish_at", "")).utcoffset() is None:
            errs.append("publish_at needs a timezone offset (+05:30)")
    except ValueError:
        errs.append("publish_at is not ISO 8601")
    if r.get("format") not in FORMATS: errs.append(f"format must be one of {sorted(FORMATS)}")
    if r.get("funnel") not in FUNNEL: errs.append(f"funnel must be one of {sorted(FUNNEL)}")
    if len(r.get("title", "")) > 90: errs.append("title (YouTube Shorts title) max 90 chars")
    sc = r.get("scenes", [])
    if not 4 <= len(sc) <= 8: errs.append(f"{len(sc)} scenes (want 5-7)")
    if not sc or not sc[0].get("title"): errs.append("scene 0 needs a 'title' (the on-screen hook)")
    product = 0
    for i, s in enumerate(sc):
        if s.get("bg", "cream") not in BGS: errs.append(f"scene {i}: bg must be one of {sorted(BGS)}")
        if s.get("camera", "zoom-in") not in CAMS: errs.append(f"scene {i}: camera must be one of {sorted(CAMS)}")
        if not (s.get("art") or s.get("phone") or s.get("board") or s.get("cta")):
            errs.append(f"scene {i}: needs art, phone, board or cta")
        if sum(bool(s.get(k)) for k in ("phone", "board", "cta")) > 1: errs.append(f"scene {i}: use only one of phone/board/cta")
        if s.get("phone") or s.get("board"): product += 1
        p = s.get("phone")
        if p:
            if p.get("screen", "chat") not in ("chat", "lock"): errs.append(f"scene {i}: phone.screen must be chat or lock")
            if p.get("pos", "center") not in ("center", "left", "right"): errs.append(f"scene {i}: phone.pos must be center/left/right")
            items = p.get("chat", []) if p.get("screen", "chat") == "chat" else p.get("notifs", [])
            if not 1 <= len(items) <= 5: errs.append(f"scene {i}: phone needs 1-5 messages/notifications")
            for m in p.get("chat", []):
                if not m.get("voice") and len(m.get("text", "")) > 120: errs.append(f"scene {i}: chat message too long (max 120 chars)")
                if not m.get("voice") and m.get("from") not in ("me", "bot"): errs.append(f"scene {i}: chat 'from' must be me or bot")
        b = s.get("board")
        if b:
            n = sum(len(b.get(k, [])) for k in ("pending", "working", "done"))
            if not 2 <= n <= 8: errs.append(f"scene {i}: board needs 2-8 cards")
            if any(len(b.get(k, [])) > 3 for k in ("pending", "working", "done")): errs.append(f"scene {i}: max 3 cards per column")
            if b.get("move") and not any(c.get("t") == b["move"].get("t") for k in ("pending", "working", "done") for c in b.get(k, [])):
                errs.append(f"scene {i}: board.move.t must match an existing card text exactly")
        if s.get("art"):
            art = s["art"]
            if 'viewBox="0 0 1080 1920"' not in art: errs.append(f"scene {i}: art must use viewBox 0 0 1080 1920")
            if not art.strip().startswith("<svg") or re.search(r"<script|<image|href=|<text|<foreignObject", art, re.I):
                errs.append(f"scene {i}: art must be a plain <svg> without script/image/links/text")
    if product < 1: errs.append("show the product: at least one scene with a phone (chat/lock) or board")
    if not sc or not (sc[-1].get("cta") or r.get("format") in ("series",) or "tickoff" in sc[-1].get("voiceover", "").lower()):
        errs.append("last scene must carry the call to action (a 'cta' card or say TickOff / the free trial)")
    quizzes = [i for i, s in enumerate(sc) if s.get("quiz")]
    if len(quizzes) > 1: errs.append("at most one quiz")
    for i in quizzes:
        q = sc[i]["quiz"]; o = q.get("options", [])
        if i == 0 or i >= len(sc) - 1: errs.append(f"scene {i}: quiz can't be first or last (the next scene reveals it)")
        if len(o) != 2 or any(len(x) > 18 for x in o): errs.append(f"scene {i}: quiz needs 2 short options (max 18 chars)")
        if q.get("answer") not in (0, 1): errs.append(f"scene {i}: quiz answer must be 0 or 1")
        if sc[i].get("phone") or sc[i].get("board") or sc[i + 1 if i + 1 < len(sc) else i].get("board"):
            errs.append(f"scene {i}: keep phone/board out of the quiz scene and the reveal scene")
    words = 0
    for i, s in enumerate(sc):
        v = s.get("voiceover", "")
        if not v.strip(): errs.append(f"scene {i}: empty voiceover")
        if re.search(r"\d", v): errs.append(f"scene {i}: write numbers as words in voiceover")
        words += len(v.split())
    if not 60 <= words <= 115: errs.append(f"voiceover is {words} words (want ~75-105 so the reel is ~30-45 s)")
    if not 4 <= len(r.get("hashtags", [])) <= 10: errs.append("use 5-8 hashtags")
    cap = r.get("caption", "").lower()
    if "tickoff.chat" not in cap and "link in bio" not in cap: errs.append("caption must end with the CTA (tickoff.chat / link in bio)")
    text = json.dumps({k: r.get(k) for k in ("title", "caption", "scenes", "thumbnail", "first_comment")}, ensure_ascii=False)
    for pat in BANNED:
        m = re.search(pat, text, re.I)
        if m: errs.append(f"banned claim: '{m.group(0)}' (no fake social proof / WhatsApp affiliation / absolute claims)")
    if re.search(r"(₹|rs\.?|inr|\$)\s*\d", text, re.I) and not (r.get("claims_check") and any("price" in c.get("claim", "").lower() for c in r["claims_check"])):
        errs.append("a price appears: add a claims_check entry for it (checked on tickoff.chat today)")
    for i, c in enumerate(r.get("claims_check", [])):
        if not c.get("claim") or not c.get("source"): errs.append(f"claims_check {i}: needs claim + source")
    if not (r.get("compliance") or {}).get("checked"): errs.append("compliance.checked must be true")
    return errs


if __name__ == "__main__":
    e = check(sys.argv[1])
    print("\n".join(e) if e else "OK")
    sys.exit(1 if e else 0)
