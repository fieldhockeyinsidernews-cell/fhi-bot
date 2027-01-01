"""Daily research: Claude searches the web, shortlists 10 field hockey stories,
scores them for viral potential, keeps the best 5, writes slide copy + caption,
then a second pass fact-checks every claim before anything is rendered.

Needs ANTHROPIC_API_KEY. Model can be overridden with FHI_MODEL.
"""
import datetime as dt
import json
import os
import re
from zoneinfo import ZoneInfo

import anthropic

MODEL = os.environ.get("FHI_MODEL") or "claude-sonnet-5-5"  # blank setting -> default
WEB_SEARCH = {"type": "web_search_20260318", "name": "web_search", "max_uses": 25}

SCHEMA = """{
  "date_label": "SUN 20 DEC 2026",
  "handle": "@fieldhockeyinsider",
  "shortlist": [ {"title": "...", "why": "...", "scores": {"reach":0-10,"emotion":0-10,"freshness":0-10,"shareability":0-10,"visual_hook":0-10}, "total": 0-50, "picked": true|false} ],   // exactly 10
  "cover": {"kicker": "THE DAILY 5", "headline": "<=32 chars, the single most clickable story as a hook", "sub": "+ 4 more stories British hockey is talking about"},
  "stories": [   // exactly 5, best first
    {"kind": "news" | "feature",
     "event_date": "YYYY-MM-DD: the day the result happened or the news was first announced (NOT the day an article about it was written)",
     "tag": "COMPETITION · PLACE (<=26 chars, uppercase). Features start with FEATURE, PREVIEW, COUNTDOWN, EXPLAINER or ON THIS DAY",
     "headline": "<=26 chars, punchy, uppercase",
     "body": "<=230 chars, 2 sentences, plain English, every fact from your sources",
     "stat": "<=6 chars, e.g. 0-4, ₹58L, 48-2",
     "stat_label": "<=34 chars",
     "source": "1-2 outlet names, e.g. FIH · NOS",
     "source_urls": ["https://..."],
     "tag_accounts": [   // 0-4 accounts this story is about: clubs, players, county/league bodies, governing bodies
       {"name": "Surbiton Hockey Club", "kind": "club" | "player" | "official" | "event",
        "handle": "instagram handle without @, or \"\" if you didn't find it",
        "handle_source": "the page where you SAW the link to instagram.com/<handle>, ideally the club's own website (not Instagram itself)"}]}
  ],
  "cta": {"headline": "THAT'S YOUR DAILY 5", "question": "<=60 chars, one easy question about today's lead story that any club player can answer from experience, e.g. Would you play a final on a Sunday night?", "follow": "Follow for the five biggest stories in British hockey, every day."},
  "story_poll": {"question": "<=60 chars, a fun or debate question for an Instagram Story poll, tied to one of today's stories",
                 "options": ["<=24 chars", "<=24 chars"],   // 2-4 short answers, e.g. "Stick in hand 🏑" / "Run it 🏃"
                 "story": 1-5},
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

FRESHNESS (the most important rule)
- This is a DAILY news channel. A "news" story (a result, signing, selection, appointment, announcement, injury,
  record, fundraising total, decision) MUST have happened or been first announced on or after {cutoff}
  ({window}). event_date is when it HAPPENED, not when someone wrote about it: a 4 December match written up on
  20 December is a 4 December story and is NOT allowed.
- Prefer news from yesterday and today. Use news from two days ago only if it is not in the already covered list.
- A "feature" story is evergreen: a preview of an upcoming event, a countdown, an explainer, a profile, "on this day",
  or a "what we know" round-up. Use every genuine fresh news story you find first, then fill the remaining slots
  with features. Never dress an old result up as new: if a feature mentions a past result, say when it happened.
- A feature must still be useful or interesting to read TODAY: something coming up, something still going on, or an
  anniversary. An appointment, selection or announcement from months ago is old news, not a feature.
- Quiet days (e.g. the Christmas break) are normal: fill them with good features (fixtures to look forward to,
  countdowns, explainers), not with old results.

STEPS
1. Search for news from {window}, newest first. Good sources: englandhockey.co.uk,
   greatbritainhockey.co.uk, scottish-hockey.org.uk, hockeywales.org.uk, thehockeypaper.co.uk, fih.hockey,
   eurohockey.org, BBC Sport, club and county association sites, local newspapers. Check the date of every
   result or announcement on the page itself.
2. Shortlist exactly 10 distinct stories. Score each 0-10 on reach (how many UK fans care), emotion (drama, pride,
   farewell, giant-killing), freshness (hours old; anything before {cutoff} scores 0 and cannot be news),
   shareability (would a player send it to their team chat or a club repost it?), visual_hook (a big number or
   score that can headline a slide).
3. Pick the 5 with the highest total: every fresh news story that is worth running comes before any feature.
   Keep the grassroots slot and at most 3 stories from one competition. Put a fresh news story first (it is the
   cover) unless there is none, in which case lead with the strongest feature.
4. NEVER repeat a story or topic covered in the last 14 days unless there is a genuinely new development since
   (then say what is new). Already covered, with dates: {history}
5. Every fact (scores, names, money, dates) must come from a page you actually read. If unsure, leave it out.
   Write in your own words; never copy sentences from articles.
6. Caption rules: hook line under 110 chars that teases story 1 (this shows before "more"), then
   "Today's hockey news in 5 slides 🏑👇", one line per story starting 1️⃣..5️⃣ with a fitting flag or emoji,
   a comment prompt that repeats the cta question word for word and ends with 👇 (never "comment 1-5"), then
   "🔖 Save this to stay up to speed", "📲 Send it to your teammates",
   "➕ Follow @fieldhockeyinsider for the 5 biggest stories in British hockey, every day",
   then a blank line and EXACTLY 5 hashtags (Instagram's limit): always #hockey and #fieldhockeyinsider, plus the 3 most
   relevant from: #gbhockey #englandhockey #scottishhockey #hockeywales #fihproleague #ehlhockey #grassrootshockey
   #indoorhockey #ukhockey #eurochamps27, or the club or event tag if it's the day's big story.
7. TAGGING (so clubs and players see and reshare the post): for every story, list in tag_accounts the clubs,
   players, county or league bodies and governing bodies it is about (the grassroots story especially: name the
   club). Known handles you can use as they are: {handles}. For anyone else, look for the Instagram link on their
   OWN website (footer or contact page) and give that page as handle_source; never guess a handle. If you can't
   find one, still list them with handle "" so we can DM them. Do NOT write @handles in the caption yourself:
   the bot adds confirmed ones to each story line.
8. STORY POLL: write one Instagram Story poll (story_poll) that fans will want to vote on: a debate, a prediction
   or a "which would you rather", tied to today's strongest story. Never mocking, never about a player's
   mistake or injury.

Reply with ONLY one JSON object, no markdown fences, matching this schema:
{schema}"""

VERIFY_PROMPT = """Fact-check this Instagram news carousel about field hockey before it is published.
Today is {today}. For EACH story, open its source_urls (and search if needed) and confirm every number, name,
score, date and claim in headline, body, stat and stat_label, and in the caption line for that story.
Also confirm event_date: the day the result happened or the news was first announced, from the source itself.
Correct event_date if it is wrong. A story marked "news" whose real event_date is before {cutoff} is stale:
set "drop": true on it and explain in verification_notes.
- If something is wrong, correct it from the sources.
- If a story cannot be verified at all, set "drop": true on it.
Keep tag_accounts and story_poll; remove a tag_accounts entry only if that person or club is not really in the story.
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


FEATURE_TAGS = ("FEATURE", "PREVIEW", "COUNTDOWN", "EXPLAINER", "ON THIS DAY", "WHAT WE KNOW")


def news_window(today):
    """News must be from the last two days; on Mondays, from Friday (covers weekend fixtures).
    Two days, because news released in the evening misses both the morning before and the morning after otherwise."""
    days = 3 if today.weekday() == 0 else 2
    cutoff = today - dt.timedelta(days=days)
    words = "Friday, the weekend or today" if days == 3 else "the last two days"
    return cutoff, f"{words}, i.e. {cutoff.strftime('%-d %B')} onwards"


def stale_or_invalid(stories, cutoff):
    """Code-level check so a stale result can never slip through, whatever the model says."""
    problems = []
    features = 0
    for s in stories:
        kind = (s.get("kind") or "news").lower()
        if kind == "feature" or s.get("tag", "").upper().startswith(FEATURE_TAGS):
            features += 1
            continue
        try:
            d = dt.date.fromisoformat(str(s.get("event_date", ""))[:10])
        except ValueError:
            problems.append(f"'{s.get('headline')}' has no valid event_date")
            continue
        if d < cutoff:
            problems.append(f"'{s.get('headline')}' is from {d.isoformat()}, older than {cutoff.isoformat()}")
    return problems


def research(today_label, history):
    """history: list of {"date","headline"} dicts (or plain headline strings, older format)."""
    client = anthropic.Anthropic()
    today = dt.datetime.now(ZoneInfo("Europe/London")).date()
    cutoff, window = news_window(today)
    recent = []
    for h in history[-120:]:
        if isinstance(h, dict):
            if h.get("date", "") >= (today - dt.timedelta(days=14)).isoformat():
                recent.append(f"{h['date']}: {h['headline']}")
        else:
            recent.append(str(h))
    hist = "; ".join(recent) or "(nothing yet)"
    import tagging
    book = tagging.load()
    handles = ", ".join(f"{n} @{h}" for sec in ("official", "clubs", "learned") for n, h in book.get(sec, {}).items()) or "(none yet)"
    prompt = RESEARCH_PROMPT.format(today=today_label, history=hist, schema=SCHEMA, handles=handles,
                                    cutoff=cutoff.strftime("%-d %B %Y"), window=window)
    feedback = ""
    for attempt in range(3):
        draft = _ask(client, prompt + feedback)
        checked = _ask(client, VERIFY_PROMPT.format(payload=json.dumps(draft, ensure_ascii=False, indent=1),
                                                    today=today_label, cutoff=cutoff.strftime("%-d %B %Y")))
        dropped = [s for s in checked["stories"] if s.get("drop")]
        checked["stories"] = [s for s in checked["stories"] if not s.get("drop")]
        problems = [f"'{s['headline']}' failed fact-check or is stale" for s in dropped]
        problems += stale_or_invalid(checked["stories"], cutoff)
        if len(checked["stories"]) != 5:
            problems.append(f"Expected 5 stories, got {len(checked['stories'])}")
        if len(re.findall(r"(?<!\S)#[A-Za-z]\w*", checked["caption"])) > 5:
            problems.append("Caption has more than 5 hashtags")
        if not problems:
            return checked
        print(f"Attempt {attempt + 1} rejected:", *problems, sep="\n - ")
        feedback = ("\n\nYOUR PREVIOUS ATTEMPT WAS REJECTED for these reasons, so replace those stories with fresh "
                    "news or honest features (5 stories in total) and keep everything else that was fine:\n- " + "\n- ".join(problems))
    raise RuntimeError("Could not build a fresh, verified Daily Five today: " + "; ".join(problems))
