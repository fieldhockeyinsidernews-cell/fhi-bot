"""Daily research: Claude searches the web, shortlists 10 field hockey stories,
scores them for viral potential, keeps the best 5, writes slide copy + caption,
then a second pass fact-checks every claim before anything is rendered.

Needs ANTHROPIC_API_KEY. Model can be overridden with FHI_MODEL.
"""
import json
import os
import re

import anthropic

MODEL = os.environ.get("FHI_MODEL") or "claude-sonnet-5-5"  # blank setting -> default
WEB_SEARCH = {"type": "web_search_20260318", "name": "web_search", "max_uses": 25}

SCHEMA = """{
  "date_label": "SUN 20 DEC 2026",
  "handle": "@fieldhockeyinsider",
  "shortlist": [ {"title": "...", "why": "...", "scores": {"reach":0-10,"emotion":0-10,"freshness":0-10,"shareability":0-10,"visual_hook":0-10}, "total": 0-50, "picked": true|false} ],   // exactly 10
  "cover": {"kicker": "THE DAILY FIVE", "headline": "<=32 chars, the single most clickable story as a hook", "sub": "+ 4 more stories British hockey is talking about"},
  "stories": [   // exactly 5, best first
    {"tag": "COMPETITION · PLACE (<=26 chars, uppercase)",
     "headline": "<=26 chars, punchy, uppercase",
     "body": "<=230 chars, 2 sentences, plain English, every fact from your sources",
     "stat": "<=6 chars, e.g. 0-4, ₹58L, 48-2",
     "stat_label": "<=34 chars",
     "source": "1-2 outlet names, e.g. FIH · NOS",
     "source_urls": ["https://..."]}
  ],
  "cta": {"headline": "THAT'S YOUR DAILY FIVE", "question": "Which story are you most hyped about? Comment 1–5", "follow": "Follow for the five biggest stories in British hockey, every day."},
  "caption": "full Instagram caption, see rules"
}"""

RESEARCH_PROMPT = """You are the news editor of Field Hockey Insider (@fieldhockeyinsider), an Instagram
news channel for BRITISH hockey fans: England, Scotland, Wales and Northern Ireland, from grassroots to GB.
(It's field hockey, never ice hockey. In copy, say "hockey" the way UK fans do.) Today is {today} (Europe/London).

EDITORIAL RULES
- Home news first: England Hockey League (Premier Division and below), Scottish and Welsh leagues, indoor
  (Super 6s, national indoor leagues), BUCS university hockey, juniors, Hockey ID and Masters, England Hockey /
  Scottish Hockey / Hockey Wales announcements, UK club news, UK players and coaches playing or coaching abroad.
- International news ONLY with British involvement: GB, England, Scotland or Wales teams, players, coaches or umpires
  in the Pro League, World Cup, Olympics, Commonwealth Games, EuroHockey, Euro Hockey League (UK clubs), etc.
- GRASSROOTS SLOT: every day include at least one regional / community story when a genuine one exists: area or
  county leagues, club milestones and anniversaries, promotions, junior and school success, new pitches, volunteers,
  players stepping up from regional hockey toward national squads. This bridges amateur and elite hockey, so prefer
  stories that link the two (e.g. a club product earning a GB call-up).
- Thin news days: you may use at most 2 non-British stories, only if they are major world hockey news
  British fans will care about, and tag them "WORLD".
- British English spelling. Friendly, punchy, never mocking players or clubs.

STEPS
1. Search widely for news from the last 72 hours, newest first. Good sources: englandhockey.co.uk,
   greatbritainhockey.co.uk, scottish-hockey.org.uk, hockeywales.org.uk, thehockeypaper.co.uk, fih.hockey,
   eurohockey.org, BBC Sport, club and county association sites, local newspapers.
2. Shortlist exactly 10 distinct stories. Score each 0-10 on reach (how many UK fans care), emotion (drama, pride,
   farewell, giant-killing), freshness (hours old), shareability (would a player send it to their team chat or a club
   repost it?), visual_hook (a big number or score that can headline a slide).
3. Pick the 5 with the highest total, keeping the grassroots slot and at most 3 stories from one competition.
4. NEVER repeat a story already covered: {history}
5. Every fact (scores, names, money, dates) must come from a page you actually read. If unsure, leave it out.
   Write in your own words; never copy sentences from articles.
6. Caption rules: hook line under 110 chars that teases story 1 (this shows before "more"), then
   "Today's hockey news in 5 slides 🏑👇", one line per story starting 1️⃣..5️⃣ with a fitting flag or emoji,
   a comment prompt ("Which one are you most hyped about? Drop the number in the comments 👇"), then
   "🔖 Save this to stay up to speed", "📲 Send it to your teammates",
   "➕ Follow @fieldhockeyinsider for the 5 biggest stories in British hockey, every day",
   then a blank line and EXACTLY 5 hashtags (Instagram's limit): always #hockey and #fieldhockeyinsider, plus the 3 most
   relevant from: #gbhockey #englandhockey #scottishhockey #hockeywales #fihproleague #ehlhockey #grassrootshockey
   #indoorhockey #ukhockey #eurochamps27, or the club or event tag if it's the day's big story.
7. Tag clubs and players in the caption line (@handle) only when you found their real Instagram handle.

Reply with ONLY one JSON object, no markdown fences, matching this schema:
{schema}"""

VERIFY_PROMPT = """Fact-check this Instagram news carousel about field hockey before it is published.
For EACH story, open its source_urls (and search if needed) and confirm every number, name, score,
date and claim in headline, body, stat and stat_label, and in the caption line for that story.
- If something is wrong, correct it from the sources.
- If a story cannot be verified at all, set "drop": true on it.
Return ONLY the corrected JSON object (same schema, plus an optional "drop" field per story and a
top-level "verification_notes" string). No markdown fences.

{payload}"""


def _ask(client, prompt):
    messages = [{"role": "user", "content": prompt}]
    for _ in range(8):  # continue through pause_turn on long searches
        resp = client.messages.create(model=MODEL, max_tokens=16000, tools=[WEB_SEARCH], messages=messages)
        if resp.stop_reason == "pause_turn":
            messages = [messages[0], {"role": "assistant", "content": resp.content}]
            continue
        text = "".join(b.text for b in resp.content if b.type == "text")
        return _parse_json(text)
    raise RuntimeError("Research did not finish")


def _parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def research(today_label, history_titles):
    client = anthropic.Anthropic()
    hist = "; ".join(history_titles[-60:]) or "(nothing yet)"
    draft = _ask(client, RESEARCH_PROMPT.format(today=today_label, history=hist, schema=SCHEMA))
    checked = _ask(client, VERIFY_PROMPT.format(payload=json.dumps(draft, ensure_ascii=False, indent=1)))
    dropped = [s for s in checked["stories"] if s.get("drop")]
    checked["stories"] = [s for s in checked["stories"] if not s.get("drop")]
    if dropped:
        raise RuntimeError(
            f"{len(dropped)} stories failed fact-check ({[s['headline'] for s in dropped]}); not publishing today.")
    if len(checked["stories"]) != 5:
        raise RuntimeError(f"Expected 5 stories, got {len(checked['stories'])}")
    if len(re.findall(r"(?<!\S)#[A-Za-z]\w*", checked["caption"])) > 5:
        raise RuntimeError("Caption has more than 5 hashtags")
    return checked
