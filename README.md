# Field Hockey Insider bot

Posts **The Daily Five** to @fieldhockeyinsider every day, with no one involved:

1. `research.py`: Claude searches the web, shortlists 10 British hockey stories, scores them for viral
   potential, keeps the best 5, writes the slide copy and caption, then fact-checks everything in a second pass.
   If any story fails the check, nothing is posted that day (you get a failure email from GitHub).
2. `render.py`: turns the stories into 7 branded 1080×1350 JPEG slides (cover, 5 stories, follow slide).
3. GitHub Pages hosts the images (Instagram's API needs public image links).
4. `publish.py`: posts the carousel with the official Instagram API.
5. `.github/workflows/daily.yml` runs it every day at 07:07 UTC. `refresh-token.yml` keeps the Instagram token alive.

Follow the setup guide to get it running. Settings (repo → Settings → Secrets and variables → Actions):

| Name | Type | What |
|---|---|---|
| `ANTHROPIC_API_KEY` | secret | Claude API key |
| `IG_USER_ID` | secret | Instagram professional account ID |
| `IG_ACCESS_TOKEN` | secret | Long-lived Instagram token |
| `GH_PAT` | secret | GitHub token allowed to edit this repo's secrets (for the token refresh) |
| `PAGES_BASE_URL` | variable | e.g. `https://yourname.github.io/fhi-bot` |
| `DRY_RUN` | variable | `true` = build everything but don't post (use for the first few days) |
| `FHI_MODEL` | variable | optional, defaults to `claude-sonnet-5-5` |

Test locally: `DRY_RUN=true python run_daily.py build && DRY_RUN=true python run_daily.py publish`
