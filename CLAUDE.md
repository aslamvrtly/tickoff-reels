# TickOff reels: how to make the next sales reel

This repo runs the TickOff (https://tickoff.chat) marketing reels for **Instagram + YouTube Shorts**.
Goal: make people **aware** of TickOff, make them **want** it, and make them **start the free trial**.
Claude writes one reel every **second day** as `reels/<YYYY-MM-DD>-<slug>/reel.json` and pushes it to `main`.
GitHub Actions then makes the Gemini voiceover, renders the video from `template/promo.html`
and schedules it on Aslam's studio API (studio.youknowwhy.co, accounts in `config.json`, posting only).
Never call any paid AI API from this repo.

## The product (only claim what tickoff.chat says)
TickOff is a simple task manager that works **inside WhatsApp**. You message the TickOff number
("Add to Acme: send the proposal on Friday") and it becomes a task under that project with the date,
on one clean board (Pending / Working / Done + Projects). Ask "What's due today?", "What's overdue?",
move dates, "done 2", create projects, "Remind me to pay rent on Sunday", "undo", or send a **voice note**.
Morning task list, reminders before due dates, quiet hours 22:00–07:00. Unlimited projects and tasks.
Web (app.tickoff.chat), iPhone and Android apps with home-screen widgets, all in sync. It sees only
messages sent to its own number and asks before deleting anything. Human support.
Price: **14 days free, no card needed**, then one monthly fee (India: ₹249/month, "less than ₹9 a day",
yearly saves 26%; card or UPI). Cancel any time. Made by The Utility Studio, Tirur, Kerala.
For: professionals, freelancers, business owners, students, everyday life.
**Re-check tickoff.chat (WebFetch) before every reel** that mentions price, trial, platforms or a feature,
and log it in `claims_check`. If the site changed, follow the site and update this section.

## Every run (scheduled daily, posts every 2nd day)
1. `git pull`. Run `python3 scripts/next_slot.py`. If it prints `NONE`, stop: nothing to do today.
   Otherwise that line is the `publish_at` for the new reel (19:00 IST, +05:30).
2. Read `content.md` (formats + idea bank), `learnings.md`, and the last 8 reels in `reels/`.
   **Never repeat a format twice in a row, never reuse a hook, joke, persona+use-case or chat example.**
3. Pick the reel:
   - **Format**: rotate through `content.md` formats; mix ≈ 60% awareness (story, POV, relatable, tips),
     25% consideration (demo, feature, persona, objection), 15% conversion (offer/trial push).
     Never 2 conversion reels in a row.
   - **Timely beats an idea from the bank**: quick web search (2–4 searches) for what's happening this week
     in India and online (exams, Diwali/Onam/Christmas/New Year rush, tax deadlines, wedding season, month-end
     invoices, back to office, viral reel trends/sounds/formats). Tie the reel to it when it fits naturally.
   - Check `learnings.md` for what performed best and lean into it.
4. Write the script like a top short-form creator, not an advert:
   - **Hook in the first 2 seconds** (scene 0 `title` + first voiceover line): a relatable pain, a bold
     question, a "POV:", a surprising fact, or "Stop doing X". No greetings, no "Introducing…", no logo intro.
   - **Story > features.** Show a real moment (missed client call, forgotten fee payment, exam week, shop
     order lost in chat, mom's grocery list…) and let TickOff solve it. One idea per reel.
   - **Show the product** in at least one scene: the WhatsApp chat (`phone`), the reminder (`phone` lock
     screen) or the board (`board`). Use realistic, specific messages in the exact TickOff style.
   - **End with a CTA** (last scene `cta` card, or the voiceover says it): soft ("Try it free for fourteen
     days") on awareness reels, direct ("Start free, no card, link in bio") on conversion reels.
   - Tone: warm, witty, Indian-English, talking to one person. Short sentences. Natural, never hype.
   - Voiceover 30–45 s total (75–105 words; Gemini reads ~2.4 words/s), 5–7 scenes, numbers written as words.
   - Optional recurring cast (builds a following): **Riya** (freelance designer, woman, shirt `#5b4cf0`, skin 1),
     **Anwar** (runs a small shop, man, shirt `#16a34a`, skin 2), **Meera** (student, girl, shirt `#ff6b6b`),
     **Sam** (busy professional, boy/man, shirt `#3a86ff`). Fictional; keep their look consistent.
   - You may change the voice per reel with `"voice"` (Gemini voices: Puck, Kore, Charon, Aoede, Leda,
     Fenrir, Orus, Zephyr) but keep `Puck` as the usual page voice.
5. Write `reels/<publish date>-<slug>/reel.json` (format below).
6. Run `python3 scripts/check_reel.py reels/<dir>` until it prints OK.
   Then test-render: `python3 scripts/process_reels.py --dry reels/<dir>`, look at 5–6 frames
   (`ffmpeg -ss <t> -i reels/<dir>/reel.mp4 -frames:v 1 /tmp/f.png`) and `thumbnail.png`; fix overlaps
   (art vs phone/board, text vs subtitles), then delete `reel.mp4`, `thumbnail.png`, `voice.wav`, `timings.json`.
7. Add the idea to the "Used" list in `content.md`, commit `Add reel: <title>`, push to `main`.

## Rules (no exceptions)
- **No fake social proof**: no user counts, ratings, downloads, "#1", "best", reviews or testimonials
  presented as real. Characters are clearly story characters, never "a customer said".
- **Product claims only from tickoff.chat** (checked that day). No invented features, integrations or AI claims.
  No "free forever". Prices: say "in India" for ₹, or don't mention a price.
- **WhatsApp**: say TickOff works *on/in WhatsApp*; never imply it is made, owned or endorsed by WhatsApp/Meta,
  never draw the WhatsApp logo. The chat UI in the template is generic.
- **No competitors by name**, no mocking other apps. "Another app you'll never open" is fine.
- No politics, religion, adult, alcohol/gambling, violence, health/medical or financial-return claims,
  real people or celebrities, copyrighted characters, music or memes with real people.
- Privacy: no real phone numbers, emails or names of real clients in chats (use Acme, Website, Marketing,
  Personal, Home, Shop, Exams…).
- YouTube + Instagram policy safe; no misleading urgency ("only today!") unless the site runs that offer.
Record the review in `compliance`.

## Scenes
Each scene: `bg`, `time`, `camera`, `voiceover`, and **one or more** of `art`, `phone`, `board`, `cta`
(only one of phone/board/cta per scene), optional `title` (scene 0 required), `big`, `quiz`.
- `bg`: `cream` (TickOff brand background: use for product scenes), `desk` (office/home desk, window,
  floor y≈1360), `shop` (shop shelves + counter, counter y≈1280), `room` (indoor, floor y≈1400), `city`,
  `village`, `mountains`, `forest`, `snow`, `desert`, `sea`, `space`, `plain` (sky only).
- `time`: `day`, `sunset`, `night`. `camera`: `zoom-in`, `zoom-out`, `pan-left`, `pan-right`, `pan-up`, `pan-down`, `static`
  (use `static` on product scenes so the UI stays sharp; the phone/board/cta don't move with the camera anyway).

**phone** (WhatsApp chat with TickOff, or lock screen), 560×980 px at y 520–1500:
```json
"phone": {"pos": "right", "chat": [
  {"from": "me", "text": "Add to Acme: send the proposal on Friday", "time": "9:41"},
  {"from": "bot", "text": "✅ Task added · Acme · Due Friday", "time": "9:41"},
  {"voice": true}
], "shown": 0}
"phone": {"pos": "center", "screen": "lock", "clock": "8:00", "date": "Monday",
  "notifs": [{"title": "TickOff", "time": "8:00", "text": "Good morning! ☀️ 3 tasks due today"}]}
```
- `pos`: `center` (x 260–820), `right` (x 470–1030, put a character left), `left` (x 50–610).
- Messages appear one by one across the scene; `bot` replies show "typing…" first. 1–5 items, ≤120 chars each.
  `{"voice": true}` = a voice-note bubble. `shown: n` = first n messages already visible (to continue a chat).
- Bot replies mirror the real product: "✅ Task added · <Project> · Due <day>", "📋 Due today (3):\n1. …",
  "⏰ Reminder! Your task “…” is due tomorrow.", "Moved to Friday ✅", "Marked done ✅".

**board** (the TickOff web board, 980 px wide at y≈520–1300, `"low": true` = y≈760–1540):
```json
"board": {"project": "Acme", "pending": [{"t": "Review the contract", "due": "Today", "p": "Acme"}],
  "working": [{"t": "Design the homepage", "due": "Thu", "p": "Acme"}], "done": [{"t": "Kick-off call", "p": "Acme"}],
  "add": {"col": "pending", "t": "Send the proposal", "due": "Fri", "p": "Acme"},
  "move": {"t": "Review the contract", "to": "done"}}
```
2–8 cards, max 3 per column, card text ≤ 26 chars. `add` pops a new highlighted card in; `move` flies an
existing card (exact text) to another column. Use one of them per scene for a clear "aha".

**cta** (the call-to-action card, y≈560–1150): `"cta": {"line": "Your to-dos, one **WhatsApp** message away.",
"button": "Start free", "points": "14 days free · No card needed"}` (or `"cta": true` for defaults).
A character can stand below it (feet y≈1800, `data-s` ≤ 0.7).

**art**: `<svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">…</svg>` for cartoon story scenes.
Leave the top 450 px clear (title/big text); keep key action above y≈1500 (subtitles sit at y≈1560–1720).
Characters (built in, empty placeholder): `<g data-char="boy|girl|man|woman" data-x="800" data-y="1760"
data-s="0.95" data-pose="amazed" data-talk="1"></g>`; poses `idle wave point think amazed shrug walk present cheer`;
`data-flip="1"` mirrors; options `data-shirt data-pants data-hair data-skin(0-3) data-hat="helmet|beanie" data-scarf`.
Objects: flat cartoon, `stroke="#0b1d3a" stroke-width="7"`, fills #5b4cf0 purple, #16a34a green, #ffe066 yellow,
#ff6b6b coral, #9fd3f2 glass, #ffffff, #9b6845 brown, #1d2230 ink. Animate with `<g class="pop|slide-r|slide-l|slide-u|slide-d|float|spin|pulse|wobble|shake|grow|blink|draw">`;
never put `transform` on the animated `<g>` itself (wrap it). No `<text>`, `<image>`, `<script>`, links, brands or logos. Each SVG ≤ ~4 KB.
When a phone or board is in the scene, art must stay out of its area.

**Text**: `title` = hook (max ~7 words, `**word**` highlighted purple). `big` = short wow text (max ~3 words).
Locked automatic style: TickOff logo chip top-left, purple progress bar, big outlined subtitles (spoken word yellow),
cream end card with the TickOff logo, "Start free", "14 days free · No card needed", tickoff.chat.
`end_line` (optional) changes the end-card line. `quiz` (optional, max one, not in product scenes):
`{"options": ["A", "B"], "answer": 0, "label": "GUESS!"}`; the next scene reveals it.

## reel.json format
```json
{
  "title": "YouTube Shorts title, ≤ 90 chars, ends with #shorts",
  "format": "mini-story | pov | demo | voice-note | persona | before-after | myth-buster | tip | feature | offer | objection | challenge | series",
  "funnel": "awareness | consideration | conversion",
  "hook_type": "e.g. relatable question / POV / bold claim / stop doing X",
  "publish_at": "2026-12-08T19:00:00+05:30",
  "voice_style": "how this reel should sound",
  "why_this_reel": "why this idea, format and timing (trend/learning)",
  "explain_en": "scene-by-scene description of what is on screen, for Aslam",
  "scenes": [ ... ],
  "thumbnail": {"text": "3–5 words with **one** highlighted word"},
  "end_line": "optional end-card line",
  "caption": "hook line\n1–2 lines of value\nquestion to the viewer\nCTA: Start free for 14 days (no card) → link in bio / tickoff.chat",
  "first_comment": "optional question to start comments",
  "hashtags": ["#tickoff", "#productivity", "..."],
  "claims_check": [{"claim": "product/price claim", "source": "https://tickoff.chat (section, checked <date>)"}],
  "compliance": {"checked": true, "notes": "why it's safe under the rules"}
}
```
- Caption: 3–5 short lines, 1–3 emoji, a question, then the CTA. 5–8 hashtags (always `#tickoff`; mix
  `#productivity #todolist #whatsapp #taskmanagement #worksmarter #freelancer #smallbusiness #studentlife #reminders`).
- Thumbnail is automatic: scene 0 full screen + dark fade + `thumbnail.text` big with one purple-highlighted word.
  Make scene 0 strong in the top half.
- Reference example: `reels/2026-12-08-todos-everywhere/reel.json`.
- To replace an already scheduled reel: delete its `status.json`, add `"replace_post_ids": ["<old post id>"]`
  and a new `"ref_suffix": "v2"`, then push.
