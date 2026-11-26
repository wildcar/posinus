# State

Current snapshot. Overwrite this file each iteration. Aim for ≤50 lines: keep pointers and
the live picture here; push detail into `AGENTS/SPEC.md` (the contract) and `AGENTS/HISTORY.md`
(the log).

## Goal

A service that scores every news item collected by the crawler (`../crawler`) on the fixed
v1 characteristic set (20 axes, integer 0–10), selects the strong ones, prepares them into
a publish-ready retelling, and posts them to the platforms.

## Now

- **Router project token, LIVE at `c5739d5` since 2026-11-26 18:54 UTC (owner created the
  project, put the token in and ran the update).** model-router-mcp is project-only since
  18:18 UTC; posinus is project `posinus` with one `mrp_…` token in `ROUTER_AUTH_TOKEN`
  (pipeline.env) and `POSINUS_ROUTER_AUTH_TOKEN` (crawler.env) and five granted pairs:
  `openrouter` × `z-ai/glm-5.3-flash`, `~typesafe/jev-latest`,
  `openai/gpt-image-2.5-sunburst`, `openai/gpt-5.6-sol`, `deepseek` × `deepseek-v4-pro`.
  A refusal of the project (`RouterRefused`) stops the evaluator / preparer / daypic run at
  the first call, marks nothing, closes the run row as `failed`, exits 3 and raises a
  `notify.py` alarm. 459 tests. Verified live: `tools/router_check.py` shows all pairs
  granted; evaluator runs 49061 and 49064 closed `ok` (17 and 4 evaluated, shadow decide
  agreed 3 of 3); preparer run 49069 generated a picture and the vision check dropped one;
  every router row since 18:56 UTC is `ok` under project `posinus` (chat, decide,
  generate_image). The refusal is read correctly off the live router: `router_check.py`
  with an invalid token prints «роутер отказал проекту (unauthenticated)…» and exits 3.
  Not seen live yet: the 08:00 MSK «Картина дня» of 2026-11-27 (`openai/gpt-5.6-sol` has
  not been called under the project), and a refused run with its `notify.py` alarm. The
  36 minutes of 401 left 30 evaluator failures and a few preparer `error` rows; all were
  retried, no `error` row remains.
- **A broken router connection fails one call, not the run, LIVE at `7d9ac4d` since
  2026-11-26 19:23 UTC.** `_post` turns a refused, reset, timed-out or cut-short answer into
  `McpError`; before, an `IncompleteRead` ended preparer run 49052 when the router
  restarted. 461 tests. Not seen on a live break.
- **«Снять новость», LIVE at `65fe88f` since 2026-11-08 (owner ran update + install.sh,
  `posinus-takedown-run.path` active).** `takedown.py` plus `posinus-takedown{.service,-run.path}`:
  a `takedown-<id>.json` request from «Эфир → Вышло» deletes the post on Telegram, VK,
  wildcar.ru and wildcar.org and flips the rows to `removed` (a refusing platform stays `ok`
  with «снять не удалось: …»). The publisher's wildcar.org section writes now go under
  `wildcar-org.lock`. 430 tests. Not tried against the live APIs: the wildcar.ru `note-delete` field set comes
  from the 2026-09-10 draft removal, the agent was not allowed to probe it again. Check the
  first real takedown platform by platform.
- **VK photo posts carry every picture of the news (2026-10-29).** Lead first, 10 at most;
  a later picture that fails to upload is skipped with a warning, the lead failing still
  fails the platform. 424 tests. Needs a `git pull` on prod.
- **VK posts carry pictures again, LIVE at `a12fa75` since 2026-10-14 20:15 UTC.** devsupport
  granted `wall`+`photos` to VK ID app 54692110; the owner re-authorized and set
  `VK_POST_MODE=photo` + `VK_ID_STORE=/var/lib/posinus/pipeline/vk-id.json` in pipeline.env.
  The photo mode posts with that user token; `vk_id_token` rolls it over 5 min before expiry
  (atomic rewrite under `vk-id.json.lock`); link mode and the daypic story keep
  `VK_ACCESS_TOKEN`. An empty `photo` from an upload server is retried on a fresh server, 3
  attempts (the 20:00 run hit one). First post: vk.ru/wall-233237778_744 (news 25618), photo
  attached, from the community. Daypic now puts a wall picture too, besides the story — watch
  the 08:00 MSK issue. A dead refresh token = `vk_id` errors, log in again via the tool. 421 tests.
- **Pictures from srcset (2026-10-12).** `_img_src` takes the widest `srcset` candidate over
  `src`; nicenews served 150x150 thumbnails stretched to 1200 px in `src`. The key also drops
  WordPress `-scaled`. LIVE at `2b5f1ef`; the 11 already published nicenews items got
  full-size pictures on wildcar.org and wildcar.ru by hand the same day. 412 tests.
- **"See also" filter, LIVE at `0cde26c` since 2026-09-27 11:41 UTC (owner-approved deploy).** `extract_illustrations` drops
  an <img> wrapped in a link to another page, anything in <nav>/<footer>, SVG, `avatar` URLs
  and <img> declared <= 50 px, before the limit; `/_next/image?url=` keys by the inner URL
  (lemediapositif used to fold into one picture). Live replay on 86 articles: candidates
  330 -> 209, 56 of the vision check's past rejects gone, 0 of its keeps lost. Blacklist
  grew 13 -> 43 the same day. 410 tests.
- **Duplicate pictures at other sizes, LIVE at `59084a5` since 2026-09-27 10:52 UTC (owner-approved
  deploy).** Candidate key drops the WordPress `-WxH` suffix (largest copy kept); after download
  a 64-bit dHash via ffmpeg (<= `IMAGE_DUP_DISTANCE` 8 bits) folds the same photo, larger file
  keeps the slot. Both run before the vision check. Offline on 740 prod pictures: 106/352 news
  carried such a copy. The queue was cleaned once by the same rules (owner ran the script):
  33 of 104 queued items lost 40 copies, 228 -> 188 pictures, none left without one. 407 tests.
- **Repeat check in the preparer, LIVE at `0f7b9d0` since 2026-09-24 (owner-approved deploy).** After the retelling, before pictures: top-8
  queued/published items of the last 30 days by title+tag stem overlap (>= 0.15), then
  `openrouter` / `z-ai/glm-5.3-flash` says whether it is the same story; a repeat is saved as
  `status='duplicate'` with `duplicate_of`, never queued. Live router check on real items:
  15/15 known repeats caught, 0 false alarms on 10 look-alikes; it also found the Bolivian
  wild cat posted three times (18232, 18302, 18782). «Эфир» lists repeats with their original.
  Items already queued are not rechecked: 17706, 19353, 17772, 19455 were dropped from the
  queue by hand (plan note «Повтор новости N», owner-approved). 400 tests.
- **Daily quota of news about Russia, LIVE at `dff5b05` since 2026-09-24 16:02 UTC** (owner
  allowed sudo; the first owner-approved run rolled back on a pipeline run holding the DB, the
  repeat went through). Checked on prod right after: plan carries `pride_russia`, quota open
  (0 shown today), but the queue of 118 had no item at >= 5 — news 18956 (Подмосковье) scored
  4. If the new sources do not fill it within a week, consider `PUB_RUSSIA_MIN=4`.
  From 2026-08-20 to 09-24 no item with pride_russia >= 5 went out: they sat at strength ~7.2
  against a published floor of 7.8 and expired (queue 117 at 8 posts/day, 10-day expiry;
  531 of ~1150 prepared items expired overall). Now `PUB_RUSSIA_PER_DAY` (1) /
  `PUB_RUSSIA_MIN` (5): until one such item first appeared today (Moscow day), the best one
  jumps to the front after operator-raised items; crawler migration `0019` adds +1 strength
  and a `pride_russia` column to `exchange_publication_order` (publisher survives the old
  view). 393 tests.
- **Final check runs in `shadow` mode on prod since 2026-09-21; decision-model questions `v2`
  since 2026-09-24.** The chat model (prod: `openrouter` / `z-ai/glm-5.3-flash`, pinned by the
  env) still decides; `~typesafe/jev-latest` (served `typesafe/jev-1.13-20260917`) answers
  beside it, both land in `final_check_shadow`. The first 66 `v1` rows (09-21..09-24) agreed
  64/66; chat vetoed nothing, both disagreements were jev false vetoes on `advertising` 0.52.
  A replay of the 14 past chat vetoes (texts re-fetched: the DB purges rejected items) and 106
  approved stories: `v1` caught 9/14 with 5/106 false vetoes; `v2` (rewritten flags + own
  advertising threshold 0.6) 11/14 with 1/106. Still missed: 13398 (Taliban-backdrop
  column), 13427 (Chernobyl wildlife — the owner ruled on 2026-09-24 it is good news, so `v2`
  is right and the chat veto was wrong), 13264 (a digest page that has since changed). Remaining false veto: 19343
  (village public debate, political 0.65). The wording was tuned on these same items, so
  the real check is the new week. **Next:** ~2026-10-01 run
  `sudo -u posinus-pipeline python3 /opt/posinus/pipeline/evaluator.py --shadow-report`
  (counts only `v2` rows). Switch the env to `decide` if jev misses no chat veto and adds at
  most 1–2 false ones; otherwise consider «veto if either says no». Base rate: ~1.8% of
  selected items get a chat veto (14 of 776 in 30 days).
- **All picture calls go through OpenRouter since 2026-09-18 ~21:26 UTC (LIVE at `7f270a7`,
  `git pull` in /opt/posinus; the scripts run in place).** The router's `codex-oauth` provider
  is switched off (every `chat`/`generate_image` to it answers «Provider 'codex-oauth' is
  disabled»), so the vision check, the generated illustrations and «Картина дня» had been
  failing. New defaults, no prod env change needed (`/etc/posinus/pipeline.env` sets none of
  these keys): generation `openrouter` / `openai/gpt-image-2.5-sunburst` (a MANUAL registry
  row with `images_api` added 2026-09-18; ~$0.005 a picture, JPEG, 1024x1536 and 1536x1024
  verified through the router), vision check `openrouter` / `z-ai/glm-5.3-flash` (7/7 correct
  in the live comparison, incl. the Google badge and a UPI logo; gpt-5.6-luna dropped a real
  surgery photo), daypic chat `openrouter` / `openai/gpt-5.6-sol` (adopted 2026-09-18; slot
  moved by crawler migration `0018`, applied by hand on prod). Params are spelled per
  provider (`evaluator.reasoning_params`, `evaluator.image_params`): OpenRouter reads
  `reasoning: {effort}` and `aspect_ratio` + `output_format: jpeg`, codex-oauth
  `reasoning_effort` and `size`; daypic measures JPEG frames too. Verified live: a prod dry
  run of the 2026-09-19 issue got a real prompt from gpt-5.6-sol with web-found holidays
  ($0.11 for the chat call — sol is $2/$10 per M plus search; luna at $0.2/$1.2 is the cheap
  alternative if that matters). To check: the first preparer run after 21:26 UTC (router
  `request_logs`: news-preparer → openrouter glm image-to-text, sunburst text-to-image) and
  tomorrow's daypic issue at 05:00 UTC. 359 tests.
- **First article in «Интересное» (2026-09-11 ~12:15 UTC, live):** the owner's folder
  `docs/interesting/AI-picture-style-part-1/` (index.md + JPEGs, committed: wildcar-site c906fe7).
  Site hook `on_nav` titles an article folder by its H1; README of wildcar-site documents the
  folder-per-article scheme. **Since ~12:45 UTC articles are in the home feed** (card «Статья»)
  and **`posinus-wildcar-org-watch.timer` rebuilds the site by itself** when the hand-edited
  sources (docs/ minus news/kartina, hooks/, overrides/, mkdocs.yml) are newer than the last
  build and quiet for 90 s — the owner drops a folder, the site follows within minutes.
- **notify no longer calls a working platform broken (2026-09-11 ~10:30 UTC, LIVE):** the
  platform alarms fire only when the platform's newest `error` row is younger than its newest
  `ok` row. Trigger: the owner got «ВКонтакте не принимает посты» at 07:09 MSK, 19 hours after
  the last `9 Flood control` of the dead Kate Mobile token and 11 accepted link-mode posts
  later. Nothing else was running against VK (journal, processes, cron checked).
- **wildcar.org restyled and restructured 2026-09-10 ~15:00 UTC (owner's request; wildcar-site
  repo).** Home = a feed of the latest 30 publications from news and pictures of the day
  together, newest first, rendered at build time by the site's hook `hooks/feed.py`; sections
  «Позитивные новости», «Картина дня», «Интересное» (owner's own articles: drop a .md into
  `docs/interesting/`), «О проекте», «Контакты» (four channel logos); palette of the VK cover,
  footer logos, Open Graph tags on every page (news pages: first picture + first paragraph).
  For the feed order the publisher and daypic now write `date:` (ISO 8601) into each page's
  front matter (LIVE at the next `git pull`, tests 350 OK); older pages fall back to mtime,
  so never rewrite an old page without restoring its mtime. Deployed through
  `posinus-wildcar-org-build.service`. Second round (~15:10 UTC, owner's review): section
  indexes are cards too, 20 per page with virtual archive pages `/news/page/N/`; the generated
  indexes lost their intro sentences; the home banner is gone; footer PNG logos fixed square.
- **New footer since 2026-09-10 ~11:45 UTC (owner's wording): «Хотите ежедневно видеть хотя бы
  одну хорошую новость? Подпишитесь:» + Telegram · Дзен · ВКонтакте · wildcar.org** — links in
  Telegram, addresses in VK text, a row of logos on wildcar.org (`/assets/logos/`, live on the
  site) and — since ~12:10 UTC, raw HTML hot-linking those files — on wildcar.ru too, text
  links in the Дзен feed; the picture of the day
  carries it too, on every platform. Addresses come from the env (`DZEN_CHANNEL_URL`,
  `VK_COMMUNITY_URL` new, defaults set). Code LIVE via plain `git pull`; first live post with
  it: the 15:00 MSK slot. Already published pages keep the old footer. **On the sites the
  Дзен logo links via `https://wildcar.org/dzen/`** (meta refresh; wildcar-site 4136906):
  RU AdList hides every element linking to dzen.ru on other sites, the owner saw three logos
  out of four (~14:05 UTC; the owner confirmed the fix in the browser ~14:20 UTC). The two wildcar.org pages already carrying the row (news 15787,
  16078) were patched by hand and rebuilt; the one wildcar.ru note with the row (16078, the
  17:00 MSK slot) still links to dzen.ru directly.
- **VK posts text only now, through a community key in `VK_POST_MODE=link` (env set by the
  owner 2026-09-10 ~09:30 UTC; code LIVE at `262bd54`, plain `git pull`).** Since 2026-09-08
  ~11:00 UTC every call with the old user token answers `9 Flood control` (VK meters API use
  per application since 2026-09-07 and cut Kate Mobile off, the app_id that token was minted
  under; not our load, not the host). A community key posts from the group but puts no
  picture on the wall by ANY route (all tried live 2026-09-10): wall upload 27;
  messages-upload photos accepted and silently dropped whether owned by a dialog user (post
  425) or by the community (post 426); `attachments=<url>` 100 «No photo given» for every
  host since `wall.parseAttachedLink` is 27; docs 15 (no Документы section); the link card
  VK draws for a URL in the text has no picture (421, 422, 424). Verified by the post page's
  `og:image`: VK's placeholder on 422/425/426, the real photo on 418/415/405. Photo mode with
  such a key now fails on the first upload with «set VK_POST_MODE=link». Kept from the day:
  the link mode (direct picture URLs on wildcar.org as the first lines — the owner turns them
  into photos by editing the post by hand — then the page URL before the source, all from
  `publication`/`daypic_publication`), the
  PNG→JPEG re-encode before upload (VK's upload servers drop PNGs silently — the August
  «no photo» errors), `tools/vk_probe.py`. Posts 424 (timer), 425 and 426 (manual tests) are
  live as text; the owner deleted the postponed probes. 15 news posts (8–10 Sep) and the
  9/10 Sep «Картина дня» stay without VK. Pictures come back only with a user token carrying
  `wall`+`photos`: owner's call whether to ask devsupport@corp.vk.com for a Standalone VK ID
  app, or live with text posts. **Meanwhile the picture of the day reaches VK as a community
  STORY** (owner's call after the trial story-233237778_456239022, 2026-09-10 ~10:25 UTC):
  new daypic platform `vk_story` (`DAYPIC_VK_STORY=1` by default when VK is on) — the
  vertical picture for 24 hours with a «Подробнее» button to the wildcar.ru page; code LIVE
  via plain `git pull`, first automatic story with the 2026-09-11 08:00 MSK issue (today's
  issue is settled and gets none). News stay text on VK. **Next step chosen by the owner: a
  VK ID application, then the devsupport request** — the redirect page
  https://wildcar.org/auth/vk-id/ is live; **the owner's application 54692110 (confidential)
  logs in: VK ID tokens for user 684651118 sit in `/var/lib/posinus/pipeline/vk-id.json`
  (service user, 0600), exchange and refresh verified 2026-09-10 ~13:35 UTC with
  `VK_ID_SERVICE_TOKEN` the owner put in pipeline.env — but the scope is `vkid.personal_info`
  only: `photos.getWallUploadServer` → 15.** The letter asking devsupport@corp.vk.com for
  `wall`+`photos` is drafted in `docs/vk-id-devsupport.md`; the owner sends it. The spare
  store `vk-id-base.json` (never exchanged) is deleted. NB the service
  key was echoed once into the agent's command output on 2026-09-10 (my `${VAR:-no}` slip);
  the owner may want to re-issue it in the cabinet and update pipeline.env. Next after the
  rights: the rolling-token store in the publisher (see docs/services.md «The road to a user
  token in 2026»).
- **The 5 and 6 September issues of «Картина дня» were redrawn by hand on 2026-09-06 20:45–20:52 UTC**
  with the new `daypic.py --day` (LIVE at `e6e4bab`, run as the service user after the owner set
  `CODEX_IMAGE_MAIN_MODEL=gpt-5.5` and restarted the router at 20:30 UTC). Both went to all four
  platforms (t.me/posinus/854 and 855, wildcar.org/kartina/2026-09-05 and -06, wildcar.ru, VK
  wall-233237778_404 and 405); gpt-5.5 as the image driver honours the orientation sentence —
  all four renditions measured 1024x1536 / 1536x1024, no «asked for a … frame» warning. The
  notify alarm for the given-up day therefore never fired: the slot's latest item is published.
- **«Картина дня» had not come out on 2026-09-05 and 06 (last timer issue 2026-09-04 05:16 UTC).** Cause was
  outside this repo: the router's codex-oauth image generation drives the `image_generation`
  tool with a fixed chat model, `CODEX_IMAGE_MAIN_MODEL=gpt-5.4` in `/opt/model-router-mcp/.env`,
  and since the morning of 5 September Codex answers it with `HTTP 400 The 'gpt-5.4' model is
  not supported when using Codex with a ChatGPT account` (the router's own registry saw gpt-5.4
  vanish from the catalog 2026-09-04 19:33 UTC and marked it deprecated, but the image path
  reads the env, not the registry). The Codex token is fine: sol/terra chat calls succeed, so
  each morning the description was written and then 4 image attempts failed and the day was
  given up (items 38 and 42). Same error hit one preparer picture (news 15238) and the
  owner's agentish app. Fix is the owner's: set `CODEX_IMAGE_MAIN_MODEL=gpt-5.5` (active in the
  catalog, untested as image driver) and restart `model-router-mcp.service`; the 5 and 6
  September issues are lost (one issue per day, «Прогнать сейчас» does not lift the attempts
  cap), first real check 08:00 MSK 2026-09-07. notify.py now alarms on this (below): LIVE at
  `136b846` (plain `git pull` in /opt/posinus, 2026-09-06 20:20 UTC); a dry run as the service
  user produced exactly one alarm, «Картина дня за 6 сентября 2026 не вышла…», and the digest
  «Вчера вышло 8 постов. Не вышла: Картина дня. …». The real message goes out with the 21:08
  UTC hourly run.
- **Profile r6 since 2026-09-06 15:06 UTC (owner, «Отбор» screen): `highlight_min` back to 8 on
  all seven axes, gates unchanged (positivity 7; heroism/clickbait/promo ≤4).** Why: under r5
  with glm the funnel selected 36–51 news a day against a fixed 8 posts a day (8 slots), so
  the queue sat at ~300 and 3–11 items a day left it by the 10-day expiry, all of them with
  strength 7.x; the preparer was retelling and illustrating ~4/5 of its items for nothing.
  The publisher takes the STRONGEST first, never the freshest: freshness is not a sort key,
  yet 93 of 120 posts in the two weeks before went out on their preparation day because the
  daily inflow always had eight items of strength ≥8. Simulation over the 446 items prepared
  2026-08-23..09-06: r6 would have passed 299 of them and every one of the 108 that were
  actually published. Not the r4 situation (empty funnel on 2026-08-16): that was the old
  model's scores; glm scores higher. Left as is: `PUB_EXPIRE_AFTER_DAYS` 10 and the
  strength-blind order (a strength floor in the preparer and a shorter expiry were discussed,
  not done). The existing queue drains by expiry on its own; no rescore. Verified live: the 15:15 UTC
  evaluator run logged `selection profile default.r6`, 3 evaluated / 1 selected (news 15294,
  inspiration 8, positivity 8), the two rejected ones carry `default.r6` in `selector_version`.
- From 2026-08-26 to 2026-11-26 every router call carried the application identity
  (`app_url=https://wildcar.org`, `app_name=Positive news`); the router's old log rows of
  posinus are found by that address. Removed when the router moved to project tokens (see
  the top entry). Verified live on prod both times by a chat call through the deployed
  pipeline code (external_user_id `posinus-app-identity-check`, openrouter/glm — the
  evaluator's own path): request_logs row 16435 carries the old address, row 16439 the
  new one.
- **Since 2026-08-26 evening the model roster is new (owner's picks)**: the evaluator runs
  `z-ai/glm-5.3-flash` via openrouter (env edit by the owner 18:41 UTC; first prod batch
  8 evaluated / 0 failed / $0.0029 — the 100-news bake-off behind the choice is in Open
  questions), the vision check defaults to `gpt-5.6-terra` (code default at `7242534`,
  live probe: answered by terra, verdict keep), and the daypic `day` slot chat model is
  `gpt-5.6-sol` (slot row updated via manage.py shell; live probe: build_prompt answered
  by sol with the real August-26 holidays; first real issue 08:00 MSK tomorrow).
  Retelling stays on deepseek-v4-pro. **Profile r5 (positivity 7, highlights 7) applied by
  the owner ~19:15 UTC through the fixed «Отбор» screen, and the chain is verified live**:
  news 12520 (93-year-old lifting weights against Parkinson's) was selected under
  `default.r5`, passed the final check, and was prepared with 2 images a minute later.
  One-off gap CLOSED by the owner's call (2026-08-26): the 17 news scored by glm under r4
  in the 18:41–19:15 window stay not_positive as they are, including the 4 that would pass
  r5 (12509, 12514, 12517, 12519) — no corrections, the funnel lives on fresh news only. Do NOT run `--rescore-all` across the model change: it
  would re-apply looser thresholds to stored v4-pro scores and flood the queue.
- **Since 2026-08-26 a selected news item passes a FINAL APPROPRIATENESS CHECK before its
  verdict is written**: the model re-reads it as the publishing editor of a positive news
  feed, and «неуместно» flips the verdict to `not_positive` (reason «Финальный контроль: …»,
  `selector_version` suffix `+veto`). Built after the Dolly Parton obituary (news 12306,
  Upworthy) passed profile r4 honestly — positivity 8, inspiration 9, and NO gate on
  negativity — and went out to all four platforms 2026-08-26 10:01 UTC with the headline
  «Умерла Долли Партон…». `--rescore-all` keeps vetoed rows down (`+veto` guard); a check
  failure leaves the item in the queue; kill switch `EVALUATOR_FINAL_CHECK=off`. Verified
  through the live router: 12306 is vetoed («главное событие — смерть»), the
  overcoming-adversity story 11471 (flood, then karate gold) passes. 313 tests. NOT YET
  LIVE — ships with a `git pull` in /opt/posinus, no install.sh, no env change. The
  published obituary itself is still up on all four platforms — taking it down is the
  owner's call (procedure: news 8949 entry, 2026-08-11).
- **The channel was silent for 38 hours to 2026-08-16 (last post 15 August 09:15 MSK) because
  the funnel was empty, not because anything here broke.** Publisher `prepared 0`, preparer
  `queue 0`, evaluator `0 selected` — while every timer ran and no post had failed in a month.
  Since 26 July the channel published 178 news against 100 selected, living on a reserve that
  ran out on 14 August, and the profile raised on 11 August cut selection from 4.51% of the
  corpus to 1.60%. **The profile is at revision 4 since 2026-08-16 (`highlight_min` 8 on all
  seven axes, owner's call)**; a full `--backfill --rescore-all` corrected 174 verdicts, of
  which 164 news are already tombstoned, so 8 fresh items (14–15 August) reached the queue.
  Next slot 09:00 MSK.
- **`PREPARER_MAX_TOKENS=4000` is too small for the current retelling prompt**: four of five
  items failed on 2026-08-16 with «DeepSeek stopped at max_tokens=4000 before returning any
  content, produced 4000 completion tokens». Raise it to 8000 in `/etc/posinus/pipeline.env`
  (the agent permission policy refuses to edit that file, so the owner does it). Items left at
  status `error` are retried by the next preparer run on their own.
- News 12306 (the Dolly Parton obituary) is off wildcar.org since 2026-08-26 19:03 UTC,
  by the 8949 procedure: `publication` row flipped to `status='removed'` (reason recorded),
  page dir deleted, index and RSS rebuilt from 228 ok items by the publisher's own
  builders, site rebuilt via the marker. Verified live: page 404, no trace in index or
  feed. The public 404 lagged a few minutes behind the origin — hel-vps's nginx cache
  serves wildcar.org and revalidates on its own TTL; no purge access from this host, and
  none was needed. Telegram (t.me/posinus/751), VK (wall-233237778_301) and wildcar.ru
  copies stay up — the owner decides separately.
- News 8949 (Shotam, military FPV drones for the US army) is off wildcar.org since
  2026-08-11: page dir removed, index and RSS regenerated by the publisher's own builders,
  its `publication` row for `wildcar_org` flipped to `status='removed'` (rows are never
  deleted; SPEC «Идемпотентность и метки»). Telegram/VK/wildcar.ru posts of that news are
  still up — the owner decides. The source ban lives on the crawler side.
- Since 2026-07-25 this is the `pipeline/` directory of the `posinus` repository, next to
  `crawler/`, and prod is migrated: the `posinus-{evaluator,preparer,publisher}` timers run
  the scripts in place from `/opt/posinus/pipeline`, config in `/etc/posinus/pipeline.env`,
  state in `/var/lib/posinus/pipeline`, user `posinus-pipeline`. A crawler update ships
  pipeline code too, so `install.sh` is only needed for unit or config changes.
- The model is `deepseek-v4-pro`: DeepSeek retired `deepseek-chat`, which had every run
  failing with HTTP 400 until 2026-07-25. It also needed a bigger token budget — v4-pro
  spends ~950 completion tokens on one evaluation, and against the old 1000 cap the provider
  returned empty content. `EVALUATOR_MAX_TOKENS` and `PREPARER_MAX_TOKENS` default to 4000.
- End-to-end verified on prod after the switch: evaluator 6 evaluated / 0 failed, preparer
  5 prepared / 0 failed, publisher 5 published with telegram, site and vk all `ok`. VK now
  lands on `vk.ru/wall-233237778_*`, so the api.vk.ru switch works.
- `evaluator.py` scores news on 20 axes via model-router-mcp and, with the `default`
  profile, writes `positive`/`not_positive` plus scores in one transaction. LIVE on prod
  (every 10 min); backfill done. ~120 positive of ~6200.
- `preparer.py` turns selected news into a **markdown** retelling (H1 title, paragraphs,
  `Источник: [имя](url)`) plus downloaded illustrations, in the pipeline-owned SQLite +
  media dir. Canonical form is `prepared_item.retold_body_md`; no HTML page anymore. LIVE
  on prod (every 15 min).
- Since 2026-08-08 the retelling call also returns content tags (3–6 short Russian
  tags, lenient parse, `prepared_item.tags` comma-separated; NULL for items prepared
  before). The publisher appends the constant news tags «позитивная», «новость»,
  «позитивная новость» at send time and puts the merged list into the tag-capable
  platforms: Эгея's tags field (after the `EGEYA_TAGS` base «добрые новости») and the
  wildcar.org page front matter (rendered by the Material `tags` plugin, enabled in
  wildcar-site commit `87ff101`). The daypic wildcar.org page carries its Эгея tags
  (`DAYPIC_SITE_TAGS`, «картина дня») the same way. Эгея notes now mirror the
  wildcar.org page: ALL pictures are uploaded — lead first, then text, then the rest,
  each with its caption on the next Neasden line (that renders as a caption inside
  the picture block — verified against the Neasden source, extension `picture.php`).
  LIVE on prod at `32ce328` (2026-08-08, two `update-ubuntu.sh` runs, own-DB `tags`
  column migrated on first open). Found on the way: Эгея's tag control is a
  multi-select `tags[]` (option text = tag name), and the flat `tags=строка` field the
  publisher had sent from day one was silently ignored — no automatically posted note
  ever carried tags, and «добрые новости» never existed as a tag on the site. Fixed with
  doseq form encoding + repeated `tags[]`; verified against the live engine with a
  throwaway draft (tags saved, the unknown tag was created, draft deleted, no public
  trace). The 17:00 MSK slot (news 8593) went out during the work with the old wire
  format: its wildcar.org page renders the tag chips, its Эгея note has no tags
  (published — not repaired). END-TO-END VERIFIED on the 19:00 MSK slot (news 8623):
  the Эгея note carries all four tags as links AND all three pictures, wildcar.org
  renders the chips. Cosmetic leftover: probe #1 (pre-doseq) created a garbage tag
  whose slug squats `pozitivnaya` inside the engine (publicly 404, zero notes), so
  the real «позитивная» lives at `/tags/pozitivnaya-2/` — fixable only from Эгея's
  admin on its host, if the owner cares. Model tags in `prepared_item.tags` start
  filling with the next prepared item (nothing new was selected since the deploy);
  the retelling dry run through the live router already returned six.
- Same day, owner's follow-up: no «добрые новости» on the notes — that was the old
  `EGEYA_TAGS` code default inherited from hermes, surfacing the moment tags started
  to actually save. `site_tags` now defaults to empty (the env knob stays; daypic
  keeps overriding it with «картина дня»), so a news note carries exactly the item
  tags. The 19:00 and 21:00 MSK notes (8623, 8515) went out with the base tag before
  the change; deleting the «добрые новости» tag in Эгея's admin would strip it from
  both at once, owner's call.
- 2026-08-09: illustrations are raster-only (LIVE at `1e53d03`, shipped by
  `git pull` in /opt/posinus between timer runs). News 8690/8710 (moya-planeta.ru)
  were prepared with nothing but the site's SVG logos: the download filter took any
  `image/*` (so `image/svg+xml` passed), unknown types were saved as `.img`, and the
  vision check skips extensionless files — so the exact junk it hunts sailed through,
  and no picture was generated because the items were not pictureless. Telegram
  (IMAGE_PROCESS_FAILED), Эгея (upload ignored, status 200) and VK (empty `photo`)
  all rejected the upload; wildcar_org, a file copy, published the logos. Fix:
  downloads keep only `CONTENT_TYPE_EXT` types, a generated picture with unknown
  magic bytes is dropped, 281 tests pass. Repair, all verified live: the three logo
  URLs blacklisted (`--ignore-image`, 5 queue copies purged), `--review-images`
  generated a picture for each emptied item, attempts reset — both went out to all
  platforms (t.me/posinus/627-628, wall-233237778_177-178), and the wildcar.org
  pages were rebuilt with the generated JPG by re-queueing just the wildcar_org rows
  (stale `.img` files removed from the content dir; live pages verified, `.img` 404).
- Since 2026-07-26 the router sees two callers: scoring sends `external_user_id` =
  `SELECTOR_NAME` (overridable with `ROUTER_USER_ID`), retelling sends `news-preparer`
  (`PREPARER_ROUTER_USER_ID`). Before that both were `news-evaluator`, so the router billed
  the retellings to the evaluator. LIVE on prod since 2026-07-26 19:22 UTC (commit `0fe0f42`,
  `update-ubuntu.sh`, no migrations, backup `pre-update-20260726T192225Z.sqlite3`) and verified
  there: `preparer.py --dry-run --news-id 3683` retold through the router as `news-preparer`
  and wrote nothing. `/etc/posinus/pipeline.env` has neither key, so both run on the code
  defaults - the file only needs an edit to override them.
- Partially resolved 2026-07-27: the wildcar.org pages and the Дзен feed now carry ALL
  downloaded illustrations with captions (`illustration_files`). Telegram, VK and Эгея
  still publish only the lead picture — that part stays open.
- `publisher.py` posts prepared news, fully automatically by timer, to Telegram @posinus,
  wildcar.ru (Эгея) and the VK community wall @positivenus; each platform enables only when
  its secret is set. Renders each format from the stored markdown; idempotent per
  `(news_id, platform)`. Since 2026-08-03 NEW posts go out on the `PUB_SLOTS` grid —
  09:00–23:00 Moscow every 2 h, one fresh item per slot, a late run still posts inside its
  slot; an emptied `PUB_SLOTS` falls back to `PUB_MIN_INTERVAL_MINUTES` inside the window.
  A failing platform is retried up to `PUB_MAX_ATTEMPTS` (8), then given up
  on so it can't block the queue. LIVE on prod: Telegram + wildcar.ru + VK all working.
  The grid is LIVE at `84c08c4` (2026-08-03 19:22 UTC, `update-ubuntu.sh`) and verified by
  a dry run through the real config: «slot 21:00 served, next 23:00». The retimed timer
  (fires exactly on the slots + :15/:45 for retries) is INSTALLED too — the owner had
  `install.sh` run at 19:27 UTC the same day; `list-timers` shows the next fires at
  :45 (retry run) and 20:00 UTC, which is the 23:00 MSK slot on the minute. All seven
  pipeline timers survived the reinstall, web and worker active.
- VK works end-to-end now: a classic `vk1.` USER token of a group admin (obtained via the
  grandfathered Kate Mobile app_id) sits in the env with `VK_GROUP_ID=233237778`; post
  wall-233237778_2 landed through the pipeline. `vk_call` targets `api.vk.ru`, live on prod since 2026-07-25.

- Since 2026-07-25 the pipeline-owned DB opens in WAL with a 30s busy timeout, and
  `record_publication` retries a locked write, leaving an `unrecorded-*` marker and failing
  the run when it cannot record a post that already went out. Found while reviewing the
  operator UI concept: the DB was in rollback-journal mode, so the first reader could have
  blocked that write and caused duplicate posts on the next run. 80 tests pass. Not yet on
  prod: it ships with the next crawler update, no `install.sh` needed.
- LIVE on prod since 2026-07-25 19:57 UTC (commit `3f50691`): the pipeline DB reports
  `journal_mode = wal`. The mode flipped on the first open after the update, verified with a
  `publisher.py --dry-run` that sent nothing.
- Operator edits land through the mailbox since 2026-07-25 (`apply_edits.py` + its path unit),
  LIVE on prod at commit `ad2eaac` and verified there: a request file for news 111 was applied in
  under five seconds, `edited_at`/`edited_by` were set and the request consumed. The test title
  and those two columns were then restored on news 111, so nothing of the check is left in the
  data.
- `notify.py` since 2026-07-25: hourly alarms (broken platform, a silent day inside an open
  window, an empty queue; since 2026-09-06 also a «Картина дня» whose generation gave the day
  up or whose platform refuses it, plus «Не вышла: Картина дня» in the digest) and a daily
  digest at 09:00 Moscow, both through the existing bot.
  Silent until the owner puts their own chat id in `NOTIFY_CHAT_ID` — never the public channel.
  LIVE on prod (commit `454a811`, both timers enabled, hourly check runs and logs that no chat id
  is set). A dry run against prod data immediately earned its keep: the first version called VK
  broken from the dead 24-attempt row left over from the old token, so alarms now count only
  failures from the last 24 hours — a false alarm on day one is how a notification channel dies.
  Owner action left: put a chat id in `/etc/posinus/pipeline.env`.
- Since 2026-07-25 the publisher takes the queue in the order the crawler computes
  (`exchange_publication_order`: operator rank, then strength, then preparation time), skipping
  held and dropped items. LIVE on prod at commit `db2c1a9`, verified by a run that read the plan
  with no fallback warning; 114 prepared items are now ordered by strength.
- Since 2026-07-25 every run leaves a `service_run` row in the pipeline DB (`runlog.py`):
  service, status, start and end, counters, effective config without secrets. The crawler UI
  reads those rows for its «Машина» block. LIVE on prod since 2026-07-25 21:44 UTC (commit
  `6835aae`): a publisher run recorded `{"published": 11, "queue": 124, "window_open": false}`
  with its config. The staleness rule proved itself immediately — `update-ubuntu.sh` SIGTERMed a
  running preparer, so its row stayed on 'running' with no way to close it, which is exactly what
  the reader reports as «прервался» past twice the timer interval.
- Since 2026-07-25 the selection rule is not in the code: `load_profile` reads
  `exchange_active_selection_profile` from the crawler DB, `selector_version` carries
  `default.r1`, and `--builtin-profile` forces the hard-coded fallback (which also kicks in when
  the view is missing or empty). `--backfill --rescore-all` re-verdicts the whole scored corpus
  from stored scores, writing only changes; it runs from `posinus-evaluator-backfill.service`,
  which has no timer and only fires on a `run-evaluator-backfill` request file. 99 tests pass.
  LIVE on prod since 2026-07-25 21:06 UTC (commit `c83cc8a`): a run triggered through the
  mailbox logs «selection profile default.r1», and `--backfill --rescore-all --dry-run` over the
  whole corpus reports 6469 news, 125 selected, 0 corrections — the thresholds in the database
  reproduce every verdict the hard-coded rule had produced. That pass takes ~18s, almost all of
  it in the join of `exchange_latest_evaluation_scores` with `exchange_latest_reviews` (two
  window-function views materialized); fine for a background oneshot, and the UI's own pivot
  reads the score view alone in 0.2s.
- Since 2026-07-25 the publisher has two safety catches, both from step 1 of
  `../docs/ui-concept.md`. The stop cock: a `pause` file in `REQUESTS_DIR`
  (`/var/lib/posinus/pipeline/requests`) holds every send, expires by itself and fails towards
  «paused» when unreadable; the crawler UI writes it. The publication window (since
  2026-08-03 the fallback for an emptied `PUB_SLOTS`, defaults 09:00–23:00): a new item only
  appears between `PUB_WINDOW_START` and `PUB_WINDOW_END` in `PUB_WINDOW_TZ`
  (Europe/Moscow), while retries of an already-public item ignore it. 92 tests pass. LIVE on prod
  since 2026-07-25 20:44 UTC (commit `2978f31`, `install.sh` run by the owner) and verified there
  end to end: the mailbox is `drwxrws--- posinus-pipeline:posinus`, the web user `posinus` can
  write into it and the pipeline user reads and removes; a `run-publisher` file started the
  service through the `.path` unit and was consumed; a pause with a deadline held two runs
  («nothing sent, the queue keeps growing») and the run after the deadline logged «pause expired»
  and deleted the file. The window is visible in every run log: «window closed, opens
  2026-07-26T05:00:00+00:00» — that is 08:00 Moscow.
- Prod backlog on 2026-07-25: 118 items `prepared` against 11 `published`. Order of exit is
  preparation time, so a strong item waits behind average ones and anything older than a couple
  of days goes out stale. This is the queue screen argued for in `../docs/ui-concept.md` (3.7),
  and it is now a live problem, not a hypothetical one. `PUB_MIN_INTERVAL_MINUTES=60` was added
  to `/etc/posinus/pipeline.env` on 2026-07-25 (owner's call) to drain it twice as fast; the
  file had no `PUB_*` key at all before, so everything else still runs on code defaults.
- Posts went out without pictures because `illustration.file_path` is absolute and the posinus
  rename left 336 rows (116 news items, 112 of them still queued) pointing at
  `/var/lib/news-evaluator/media/...`. The files themselves were moved and all 336 are present
  under `/var/lib/posinus/pipeline/media/`, so nothing was lost. Fixed in code, not in data:
  the publisher falls back to `MEDIA_DIR/<news_id>/<filename>`. The stale rows can be rewritten
  LIVE on prod (commit `b885377`, 2026-07-25 20:07 UTC). The 336 stale rows were then rewritten
  to the new prefix on 2026-07-25 20:15 UTC (owner authorized the direct UPDATE); all 370
  `illustration` rows now point at an existing file, and news 111 renders `image=True` without
  the fallback. Backup taken before the rewrite:
  `/var/lib/posinus/pipeline/pre-mediapath-20260725.sqlite3`.
- One VK row is a dead tail, not a live failure: news 6775, 24 attempts, error 27 (group auth),
  accumulated before the classic user token was installed. 15 VK posts are `ok`, so the token
  works; the item is past `PUB_MAX_ATTEMPTS` and finalizes best-effort on the next real run.

- The evaluator asks the model for a rubric and writes it to `exchange_news_topic` with the verdict
  (2026-07-26). The list is closed and lives in the crawler DB; an unusable answer lands on the
  placeholder and shows in the run counter «без темы» rather than costing a second paid answer.
- `retention.py` (daily, 03:30 UTC) is the only thing that deletes pipeline files: pictures of an
  unpublished candidate after 10 days, of a published item after 30, plus media directories no row
  knows about. Rows are never deleted. Before it the media directory grew ~40 MB a day: 113 MB in
  three days, 129 directories, 370 files. NOT YET DEPLOYED as of this writing.
- A prepared item that waited `PUB_EXPIRE_AFTER_DAYS` (10) is taken off the queue by the publisher
  (`status = 'expired'`), unless it is already public somewhere or held by the operator. Retention
  deletes files only for rows already out of the queue, so «картинок нет, а новость ещё выйдет»
  cannot happen. Visible on «Эфир» as «Снятые с очереди» and in the flow as «снята с очереди».
- The preparer was resurrecting published items: only `status = 'prepared'` counted as done, so a
  published row came back into the queue and was retold — 215 preparations over 129 news items in
  the 24 hours before the fix, and ten posts with their publication date rewritten to today. Fixed
  on 2026-07-26 together with `mark_published`, which now keeps the first date. Nothing was posted
  twice: every `publication` row already said `ok`.

- Since 2026-07-27 the publisher has a fourth platform, `wildcar_org`, and telegram posts
  the WHOLE retelling. wildcar.org (static MkDocs site on this host) gets a news section:
  the publisher writes `news/<id>/index.md` + all pictures into
  `/var/lib/posinus/wildcar-org`, regenerates the section index and the Дзен RSS feed
  (`news/rss.xml`, marked up per dzen.ru/help requirements), touches the
  `rebuild-wildcar-org` marker for the new `posinus-wildcar-org-build` units (user keeper +
  group posinus, rsync into `~/repo/wildcar-site/docs/news` + `mkdocs build`) and waits for
  the page URL to go live. Telegram switched from sendPhoto (1024-char caption, which cut
  most retellings to one paragraph) to sendMessage with the full text and the picture as a
  link preview from wildcar.org; the length limit is now counted on the visible text — the
  old raw-HTML count alone was costing a paragraph (news 7169 fit 2 of 4, posted 1).
  Дзен needs no adapter: it polls the RSS itself once the owner connects the feed.
  16 tests added, 180 pass. Code is on prod (commit `c23faf8`, `update-ubuntu.sh`,
  2026-07-27 12:22 UTC, backup `pre-update-20260727T122224Z.sqlite3`) and verified by a
  dry run of news 5745 through all four platforms: wildcar_org built the page with 4
  images, telegram rendered 1416 chars of full text with the preview
  `https://wildcar.org/news/5745/1.png`. NOT YET LIVE — the platform is off until the
  owner runs `install.sh` (new build unit + content dir), sets WILDCAR_ORG_BASE_URL in
  `/etc/posinus/pipeline.env`, connects the feed in the Дзен studio and turns the телеграм
  autopublisher off there.

- Since 2026-07-27 (second pass, owner's feedback) telegram is back to sendPhoto with a
  caption: the Дзен телеграм autopublisher — the way dzen.ru mirrors the channel until it
  reaches 10 subscribers and can take the site RSS — drops posts longer than ~1500 visible
  chars, so full retellings had to go. The cap is `TG_TEXT_LIMIT` (1500; Telegram's own
  1024 for photo captions applies on top), counted on visible text, and a truncated
  caption links «Полный текст на wildcar.org» to the news page. The preparer got two
  fixes in the same pass: illustration candidates are de-duplicated by URL-without-query
  (og:image almost always repeats the lead figure with other sizing params; the duplicate
  donates its caption) plus byte-identical downloads are dropped, and the original
  English captions ride in the retelling call as a «Подписи к иллюстрациям» block,
  coming back translated in `captions` — lenient like the rubric, an unusable array
  keeps the originals at no extra model call. 11 tests added, 191 pass. LIVE on prod at
  `73a2db8` (2026-07-27 22:51 UTC, via `git pull` in /opt/posinus: `update-ubuntu.sh` is
  blocked by the dead nodesource apt repo, see AGENTS/ENV.md), verified by a dry run of
  news 5616 — telegram is a photo upload again, 817 chars against limit 1024. To check
  after the next preparer run: `illustration.caption` comes out Russian.
- Since 2026-07-29 a news item that ends up with zero pictures gets one generated from
  the retelling: router `generate_image`, provider `IMAGE_PROVIDER` (default
  `codex-oauth` → `gpt-image-2`), stored as a normal illustration with
  `source_url = generated://<model_id>`. Failure is non-fatal; dry runs never spend an
  image call. 8 tests added, 205 pass. LIVE at `64d5e7e` and verified end-to-end
  2026-07-29 ~15:00 UTC after the owner refreshed the router's codex auth.json: a
  sandbox `generate_illustration` call returned a 2.9 MB photorealistic PNG from
  `gpt-image-2`, no text or logos on it, saved as `1.png` with
  `source_url = generated://gpt-image-2`. The router's codex credential is its own login
  session (owner, 2026-07-29) — no rotation seesaw with other holders; if it expires,
  the symptom is a 401 in the logs and pictureless posts until the owner re-logs it in
  (`../AGENTS/ENV.md`).
- Since 2026-07-28 retellings keep long dashes: the owner lifted the humanizer-ru dash
  ban («длинные тире — прекрасны»), so the prompt line and `normalize_ru` are gone.
  Already-prepared items keep their hyphens; nothing is rewritten retroactively.
- Since 2026-07-28 the preparer keeps an image blacklist: `ignored_image` in its own DB,
  matched by URL without query. A listed candidate is dropped before download, takes no
  slot in the four-image limit and its caption skips the translation call.
  `preparer.py --ignore-image URL [--note "…"]` adds an entry and purges the picture from
  prepared-but-unpublished items (published and operator-edited ones stay). First entry:
  the Optimist Daily logo, which published as the lead picture of news 7113. 6 tests
  added, 197 pass. LIVE at `42e0383` (2026-07-28 08:01 UTC, `update-ubuntu.sh`): the
  logo is blacklisted and its 8 queued copies are purged — four of them were lead
  pictures. With the owner's go-ahead the other sources' logos followed the same day:
  GNN ×2, ScienceDaily, nsknews, sunnyskyz, RTBC — then on 2026-07-29 AP's boilerplate
  (share-image placeholder, promo banner, Google Play badge; wildcar.org/news/1624).
  10 blacklist entries, 29 queued copies purged in total, none left on a prepared item.
  Caveat: dims.apnews.com keys embed the crop signature, so a different crop of the same
  AP placeholder would slip through — matching the `?url=` asset is the fix if it does.
- Since 2026-07-30 downloaded pictures are also judged by LOOKING: each goes to the
  router's `chat` tool as an image (`IMAGE_CHECK_PROVIDER`, default `codex-oauth`), and an
  explicit `drop` verdict deletes it — logos, banners, badges, text cards, watermarked and
  off-topic photos. Lenient: any failure keeps the picture; >8 MB and unknown-MIME files
  are skipped. `--review-images` swept the pre-check queue on prod (2026-07-30 11:24 UTC):
  197 pictures of 74 items, 51 dropped, incl. the UPI header + Google badge from the
  owner's news-7464 report; the 6 items it emptied got pictures generated from their
  stored retellings (2026-07-30 ~11:50 UTC), and the sweep now ends by doing that itself.
  LIVE at `9e052ae`+`e38cfcd`+the slash commit; 254 tests pass.
- The sweep's flaky ECONNRESETs root-caused by the owner (2026-07-30): FastMCP answers
  `/mcp` with a 307 to `/mcp/` WITHOUT reading the request body, so megabyte POSTs died
  on the redirect — there is no 4 MB message cap. `router_url` now defaults to `/mcp/`
  everywhere (evaluator, crawler settings, env examples, `/etc/posinus/pipeline.env`),
  the retry and the 2.5 MB gate are reverted (the vision-check cap is 8 MB, a sanity
  bound); the 3.7 MB GIF that used to reset passed 4 of 4 through `/mcp/` live. Killing
  the redirect inside model-router-mcp (and its 401-without-draining twin) stays open.

- Since 2026-07-29 the pipeline has a fourth deliverable: «Картина дня» (`daypic.py`,
  ported from ~/repo/ort_bot). Slots (prompt pair, style list, caption, local time,
  model hints, the two sizes) live in the crawler DB (`exchange_daypic_slot`,
  migrations `0012`+`0013`, seeded `day` slot switched OFF) and are edited on the
  crawler's «Картина дня» page. Per issue the chat model returns JSON {prompt,
  description} built from the date and a RANDOM style that never repeats within the
  slot's month; the picture is drawn TWICE from that prompt (vertical 1024x1536 for
  telegram and the pickup file, horizontal 1536x1024 for the sites and VK; horizontal
  failure falls back to vertical) and posted with «<title> · <дата>» + description to
  wildcar.org (own `kartina` section, synced by the build script), telegram, Эгея and
  VK. Files: `/var/lib/posinus/pipeline/daypic/<date>-<slot>[-wide].<ext>` — stable
  names for the owner's bot. Own tables `daypic_item`/`daypic_publication`; retention
  deletes both files after `DAYPIC_KEEP_DAYS` (90), rows stay. 34 daypic tests, 239 pass
  total; crawler side 138 pass. LIVE AND ARMED at `46be072` (2026-07-29 22:09 UTC,
  `update-ubuntu.sh`, backup `pre-update-20260729T220929Z.sqlite3`): migrations
  `0012`+`0013` applied (the unedited seed texts were refreshed by 0013), the owner ran
  install.sh and ENABLED the `day` slot, the timer fires every 15 min, and a triggered
  run on prod logged «1 slot(s) enabled, platforms [wildcar_org, telegram, site, vk]» —
  correctly not due before 08:00 MSK. `/etc/posinus/pipeline.env` has no DAYPIC_* keys,
  so everything runs on code defaults. The FIRST REAL ISSUE is OUT
  (2026-07-29 22:28 UTC, via the run-now request): wildcar.org/kartina/2026-07-30/,
  t.me/posinus/525 and wildcar.ru all ok; VK's upload server returned an empty `photo`
  once (transient — the timer retries up to PUB_MAX_ATTEMPTS, then best-effort). Both
  renditions were re-encoded by the owner's `preparer.shrink_image` (ffmpeg, rode into
  `a8f295a`) from ~3 MB PNG to ~0.5 MB JPG — and both came out 1536x1024, so telegram
  got a horizontal picture: codex-oauth ignores `params.size`. Since 2026-07-30 the
  orientation is stated in the prompt as well (`ORIENTATIONS`) and the result is
  measured; the 2026-07-30 issue itself was left published as it went out. A dev
  dry run through the live router already returned a valid JSON pair (prompt +
  description, random style, real July-30 holidays).

- Since 2026-08-09 the daypic chat call is codex-oauth `gpt-5.5`, reasoning `medium`,
  web search ON (owner's request; migration `0015` adds `chat_reasoning_effort` and
  `chat_web_search` to the slot and sets them). The system prompt no longer forbids
  search — it sends the model to look the date up in the web, Russian holidays first —
  and the task now asks for a small cheerful visual surprise hidden in the frame. LIVE
  at `d335c2c`. It took two router fixes to actually work (`model-router-mcp` `42a8a01`
  and the system-message one after it): codex-oauth rejected a messages-only request
  and then rejected the `system` item outright, so every run had been falling back to
  the built-in template. Verified live at 18:14 UTC: gpt-5.5 answered with three
  `web_search` timeline steps (router log 10431), real 9 August holidays (День
  строителя, Пантелеймон Кочанный, Международный день коренных народов) and a домовой
  in a builder's helmet hidden among the cabbages. Today's issue was already published
  on the old prompt; the new one goes out with tomorrow's 08:00 MSK run. Since
  `e5f8410` (migration `0016`) the plate at the bottom opens with the date itself —
  «9 августа • День строителя • …» — because the day used to live only in the post
  title.

- Since 2026-08-09 the daily picture has a PICKUP CONTRACT for outside consumers:
  `<день>-<слот>.json` beside the pictures in `DAYPIC_DIR`, carrying the day, slot,
  title, the day's description, the exact vertical and horizontal file names, style,
  image model and generation time. Written last and renamed into place with
  `os.replace`, and written before any platform — so its presence means «сегодня
  готово», its absence «ещё нет», and a broken площадка cannot delay a consumer that
  goes by the clock. It exists because the directory alone was a guess: the extension
  is not fixed (`shrink_image` re-encodes a heavy PNG to JPEG and deletes the
  original), a poller could catch a half-written file, and the description lives in
  the pipeline's own DB, which nothing outside may read. LIVE at `d6915d6`, with 11
  manifests backfilled for the pictures already on disk. The consumer is the owner's
  `@wildaiapi_bot` (`~/repo/ort_bot`, runs as keeper): it picks the VERTICAL picture
  up at 08:00 and broadcasts it to its subscribers — the owner's call on 2026-08-09,
  taken instead of having the pipeline push through a second bot token. Access is a
  narrow ACL rather than the `posinus` group: keeper got traverse on
  `/var/lib/posinus` and `pipeline/`, read on `daypic/`, plus a default entry so new
  files inherit it (verified with a probe written as posinus-pipeline); the crawler
  DB stays closed to it. Left for the bot's side, in its own repository: read the
  manifest, and switch off its own 01:00 picture-of-day so subscribers get one
  picture a day instead of two.

- Since 2026-08-11 the day's description carries no source references: with web
  search on, gpt-5.5 was appending a «Источники: calend.ru/…» tail to the caption
  (the 2026-08-10 and 2026-08-11 issues went out with it). The reply format now
  forbids links and source lists, and `strip_source_links()` cleans what still
  leaks — markdown links, bare URLs with or without a scheme, the «Источники: …»
  sentence — before the caption is stored. 292 tests pass. LIVE at `0bf793c`
  (update-ubuntu.sh, 2026-08-11 07:47 UTC, backup
  `pre-update-20260811T074736Z.sqlite3`) and verified through the live router:
  a `build_prompt` call for today returned a clean three-sentence description,
  and the stripper applied to the already-published 2026-08-11 caption removes
  exactly the sources tail. The published posts of 2026-08-10/11 keep their
  tails — not repaired.

- Since 2026-08-11 (owner's channel feedback, second change of the day): the
  retelling prompt demands a self-sufficient headline — кто и что сделал,
  понятно без открытия текста; teasers like «Незнакомка с подносом» are
  forbidden, with a worked replacement example in the prompt. And every news
  post now ends with the owner's standing footer («Хотите ежедневно видеть
  хотя бы одну хорошую новость? Подпишитесь на канал. А какая добрая история
  запомнилась вам за последнее время?»), appended by the publisher at send
  time like NEWS_TAGS — never stored in `retold_body_md`, so already-prepared
  items get it too. Wording per platform: «на канал» in telegram, «на
  сообщество» on VK, a link to t.me/posinus (from `TELEGRAM_CHANNEL_USERNAME`)
  on wildcar.ru, wildcar.org and in the Дзен feed's content:encoded. In
  telegram the footer counts against the visible-text limit and is never
  dropped — paragraphs give way, so a long retelling loses one more paragraph
  to it (the «Полный текст» link compensates). Old headlines are not
  regenerated — the new rule starts with the next prepared item. 297 tests
  pass. LIVE at `73989ec` (update-ubuntu.sh, 2026-08-11 13:11 UTC, backup
  `pre-update-20260811T131132Z.sqlite3`), verified by a prod dry run of
  news 8949 through all four platforms: telegram 982 chars against limit
  1024, site 1168, vk 1175, wildcar_org 1418 — the footer is inside every
  count. The first headline on the new prompt arrives with the next
  prepared item.

## Next

1. Prompt calibration and soft profiles («Россия» / «Международное»). The `default` profile
   selected 0 of 6 in the first clean v4-pro batch, so calibration should account for how the
   new model scores, not only for the thresholds. The tooling for this now exists: the «Отбор»
   screen shows what a draft would pass on the current corpus, so calibration is an operator
   session rather than a code change.
2. Register `deepseek-v4-pro` properly in model-router-mcp: its `bootstrap.py` still seeds
   only the retired `deepseek-chat` and `deepseek-reasoner`, so the live entry is a manual
   registry row whose prices were copied from deepseek-chat. Costs in the logs are estimates
   until the real v4-pro pricing lands in `/registry`.

## Open questions

- Scoring and topics through jev (replay 2026-09-24, 300 glm-scored news, 150/150 by verdict,
  no code change). Topics as one `choice`: 82% agree with glm (glm vs its own rerun: 89%);
  Russian descriptions from `exchange_topic` work as well as English. 20 axes as `score`
  (6 steps, EV x2 -> 0–10) in one call with the topic: $0.00015 and ~0.3 s per news vs glm
  $0.00078. Emotional axes track glm (r 0.86–0.98), judgement axes less so (interestingness
  0.71, memorability 0.72, importance 0.67, impact_scale 0.63; glm-vs-glm 0.87–0.93).
  Selection by profile r6: best-fit jev thresholds (positivity >= 6, highlight >= 7.5, gates
  <= 6) agree with glm on 248/299, vs 264/299 for glm against its own rerun, 233 against the
  rerun. Second pass with concrete 6-step ladders per axis
  (`docs/experiments/2026-09-24-jev-axes.md`): importance 0.67 -> 0.85, impact_scale -> 0.71,
  memorability -> 0.77, interestingness unchanged 0.71; selection cross-validated 248/298 vs
  glm-vs-rerun 263/298 (generic steps 245). The gap to glm's own noise shrank but stayed
  (~5 points). Owner's blind review 2026-09-25 of the 45 disagreements: glm right 18, jev 13,
  unsure 14. jev lets in lifestyle/service pieces (recipes, style tips) and undervalues
  science discoveries; it catches small animal and kindness stories glm drops. Decision so
  far: scoring stays on glm, jev stays on the final check. Detail in the experiment doc.
- Long-term model choice. Bake-off 2026-08-26 over 100 scored news (30 baseline-positive)
  against v4-pro under profile r4: `z-ai/glm-5.3-flash` (via openrouter, adopted in the
  router registry) keeps 14/30 with 2 false and tracks best after loosening to
  positivity≥7 / highlight≥7 (24/30, 7 false, same total volume as today, ~$3/mo);
  `openai/gpt-5.6-luna` inflates most axes by +0.8..+1.2 and even calibrated tracks worse
  (19/30, 6 false, ~$5/mo); `deepseek/deepseek-v4-flash` and `gemini-3.1-flash-lite`
  dropped in the 14-news smoke round. All four vetoed the obituary in the final check;
  zero JSON retries anywhere. Switch = env edit (owner) + profile revision 5; do NOT run
  --rescore-all across the model change — old v4-pro scores under looser thresholds would
  flood the queue. Current model deepseek-v4-pro costs ~$47/mo since the 2026-08-17 price
  rise.
## Resolved

- News 3143 stays unpublished on telegram, and 6775 on VK — the owner's call
  (2026-07-30): both are already finalized best-effort and out of the queue, no
  attempts are being burned, and newer news reach VK fine. The best-effort give-up
  worked exactly as designed; no repair, the `error` rows in `publication` are just
  history. New items are shrunk at preparation time (`shrink_image`), and nothing
  else in the media tree exceeds Telegram's cap. The ~20 MB wildcar.org page was
  DELETED instead (owner, 2026-07-30): the `(3143, wildcar_org)` publication row
  removed so the next publish cannot resurrect it, the page dir gone, index + RSS
  regenerated via the publisher's own builders, rebuild verified live (404, no
  references). wildcar.ru and VK copies stay; the two 10 MB PNGs in
  `media/3143/` are left for retention to purge on schedule.

- VK live: publisher posts to @positivenus with a classic user admin token; the community
  (214/27) and VK ID `vk2.a`/1051 dead ends are documented in `docs/services.md`
  (owner, 2026-07-24).
- Publish at most one NEW news per 2h (`PUB_MIN_INTERVAL_MINUTES=120`); a failing platform
  is given up after `PUB_MAX_ATTEMPTS` so it can't block the queue (owner, 2026-07-23).
- Prepared retelling is stored as markdown, not HTML: no platform consumes HTML, and it
  kills the HTML→paragraph round-trip in the publisher (owner, 2026-07-23).
- Publishing is full-auto (no approval gate); platforms Telegram + wildcar.ru + VK; MAX
  dropped (owner cannot create a MAX bot) (owner, 2026-07-23).
- Strict `default` rule is intended; retelling generated fresh (owner, 2026-07-23).

## Deferred

- —
