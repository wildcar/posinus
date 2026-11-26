# Services: preparer and publisher

Operational reference for the two pipeline services that turn selected news into
published posts. For *what* they produce (the behavior contract) see `AGENTS/SPEC.md`,
sections «Подготовка отобранных новостей» and «Публикация». This file is *how they run*:
units, config, storage, commands, and gotchas.

Both are single-file, stdlib-only Python scripts deployed at `/opt/posinus/pipeline/`
next to `evaluator.py`, run as the `posinus-pipeline` user (supplementary group
`posinus`) by systemd oneshot services plus timers. Everything is installed and
updated by `sudo bash deploy/install.sh` (the owner runs it — agents do not create
system users).

## Pipeline at a glance

```
crawler ──> evaluator ──> preparer ──> publisher
            (score +      (retelling   (post to
             select)       + images)    platforms)
```

| Service | Script | Timer (unit) | Cadence | Calls the model? |
|---------|--------|--------------|---------|------------------|
| evaluator | `evaluator.py` | `posinus-evaluator.timer` | every 10 min | yes |
| preparer  | `preparer.py`  | `posinus-preparer.timer`  | every 15 min | yes |
| publisher | `publisher.py` | `posinus-publisher.timer` | on the slots (09–23 MSK, every 2 h) + :15/:45 for retries | no |

## Shared storage (evaluator-owned DB)

`/var/lib/posinus/pipeline/evaluator.sqlite3` (owner `posinus-pipeline`, mode 0750). The
crawler exchange contract forbids clients from writing any table but its two exchange
tables, so all prepared artifacts and publication state live here, keyed by `news_id`.

- `prepared_item(news_id PK, status, retold_title, retold_body_md, model_id, prepared_at, published_at, error)`
  — `status`: `prepared` → `published`, or `error`.
- `illustration(id, news_id, position, file_path, caption, source_url, downloaded_at)`
- `publication(news_id, platform, status, url, error, attempts, updated_at)` — one row per
  `(news_id, platform)`; `status` is `ok` or `error`.
- `final_check_shadow(id, news_id, created_at, title, chat_*, decide_*, probabilities, error,
  questions)` — written by the evaluator in `EVALUATOR_FINAL_CHECK_MODE=shadow`: the chat
  verdict that was written beside the decision model's verdict, probabilities, cost and
  latency of both, and the question wording (`FINAL_CHECK_QUESTIONS_VERSION`; rows from before
  the column are `v1`, the column is added on open). Read it with `evaluator.py
  --shadow-report`, which counts only the current wording. Created on first use.

The DB runs in WAL with a 30-second busy timeout, so a reader cannot block the write
that records an already-sent post. That write retries on a lock and, if it still fails,
drops an `unrecorded-<news_id>-<platform>-<timestamp>.txt` marker next to the DB and
fails the run: the post is public with no row, and the next run would send it twice.

Images live in `/var/lib/posinus/pipeline/media/<news_id>/`. `illustration.file_path` is
absolute, so it goes stale when the media directory moves: the posinus rename left 336 rows
pointing at `/var/lib/news-evaluator/media/...`, and those items published as text with no
picture. The publisher now falls back to `MEDIA_DIR/<news_id>/<filename>` when the stored path
is gone and logs the substitution, so a move heals itself; a picture that is missing in both
places logs a warning and the post goes out without it. There are no HTML pages: the
retelling is markdown in `prepared_item.retold_body_md`. An older DB auto-migrates on open
(`migrate_own_db` adds `retold_body_md` and backfills it from the previously stored HTML,
no model calls, no manual step).

## preparer.py

Takes selected news (`exchange_latest_reviews.decision = 'positive'`) that are not yet
prepared, in batches. For each item it re-fetches the article (respecting robots),
extracts illustrations with captions (og:image, `figure`/`figcaption`, lazy `img`), asks
the model for a fresh lively Russian retelling (JSON `{title, body[]}`), stores a markdown
document plus the downloaded images, and marks it «Подготовлено». On a per-item failure it
writes `status='error'` with the message; the item re-enters the queue on the next run.

Two illustration quirks are handled here. Duplicates: og:image is usually the lead figure
again with different sizing parameters in the URL, so candidates are de-duplicated by
URL-without-query (a duplicate donates its caption to the kept copy) and byte-identical
downloads are dropped. Captions: the original (English) captions ride along in the same
retelling call as a «Подписи к иллюстрациям» block and come back translated in a
`captions` array; an unusable array keeps the originals and never fails the retelling —
same leniency as the rubric, one paid call either way.

The same call also asks for content tags (a `tags` array, 3–6 short Russian tags), stored
comma-separated in `prepared_item.tags`. Same leniency again: an unusable array leaves
the column NULL and the item still goes out — the publisher appends the constant news
tags («позитивная», «новость», «позитивная новость») at send time either way.

Every stored picture heavier than 400 KB — downloaded or generated, GIFs excepted so
animation survives — is re-encoded on arrival by `shrink_image`: ffmpeg, JPEG capped at
1600 px wide. Telegram refuses photos over 10 MB, and the wildcar.org pages were
shipping 10 MB originals to readers. ffmpeg (`/usr/bin/ffmpeg`) is the one non-Python
binary the pipeline shells out to; when it is missing or fails, the original file stays
and the item publishes with it as before.

There is also an image blacklist, `ignored_image` in the pipeline's own DB, matched by
URL-without-query. The typical entry is a source site's logo, which the parser mistakes
for an illustration. A blacklisted candidate is dropped before download, takes no slot in
the four-image limit and its caption never reaches the translation call. Add an entry
(this also purges the image, row and file, from prepared-but-unpublished items; published
and operator-edited ones are left alone):

```bash
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
  python3 /opt/posinus/pipeline/preparer.py --ignore-image URL --note "why"'
```

Every downloaded picture is shown to a vision model (the router's `chat` tool with the
image attached, provider `IMAGE_CHECK_PROVIDER`, default `openrouter` / `z-ai/glm-5.3-flash`) which answers
`keep` or `drop`: the `ignored_image` blacklist matches by URL and catches a source's
logo only after an operator has seen it published, while the model catches it the first
time by looking. A `drop` verdict deletes the picture with its file; a router failure or
an unusable reply keeps it, so the check can only improve on the old behavior. Files
without a known MIME or over 8 MB are kept unchecked — junk graphics are small, a file
that heavy is almost certainly a real photograph. (Large bodies require the router URL
with its trailing slash, `/mcp/` — see the ECONNRESET quirk in `../../AGENTS/ENV.md`.)
`preparer.py --review-images` runs the same check over the already prepared, not yet
published, not operator-edited queue — for items prepared before the check existed;
generated pictures are skipped. A queued item left (or found) without a single picture
then gets one generated from its stored retelling, as at preparation time.

A news item that still has zero pictures after download (none in the article, or all of
them blacklisted/filtered/dropped by the vision check) gets one generated from the retelling: the router's
`generate_image` tool, provider `IMAGE_PROVIDER` (default `openrouter`; empty turns the
feature off, `IMAGE_MODEL` pins a model — default `openai/gpt-image-2.5-sunburst`, and on
OpenRouter it must stay pinned: its images-endpoint models are manual registry rows the router
does not rank, so an unpinned request lands on `openrouter/auto`, which answers with text).
The frame travels as the provider spells it (`evaluator.image_params`: `size` for
codex-oauth, `aspect_ratio` + `output_format: jpeg` for OpenRouter). The file is stored as a normal illustration
with `source_url = generated://<model_id>`, so provenance stays visible in the DB. A
generation failure never fails the preparation — the item publishes without a picture,
as it always did. A dry run only logs that it would generate.

Config (in `/etc/posinus/pipeline.env`):

- `PREP_BATCH` (default 5) — selected news prepared per run.
- `EVALUATOR_DB_PATH`, `MEDIA_DIR`, `NEWS_DB_PATH`, `PREPARER_USER_AGENT`.
- Model routing: `ROUTER_AUTH_TOKEN`, `ROUTER_MCP_URL`, `EVALUATOR_PROVIDER`,
  `EVALUATOR_MODEL` (empty → router picks), `EVALUATOR_TIER`.
- `ROUTER_AUTH_TOKEN` is the posinus PROJECT token (`mrp_…`) since 2026-11-26. It names
  the application too: `ROUTER_APP_URL` / `ROUTER_APP_NAME` are gone, the router ignores
  `app_url` / `app_name`. The project is served only the provider/model pairs granted to
  it; see «Router refusals» below.
- `PREPARER_ROUTER_USER_ID` (default `news-preparer`) — `external_user_id` of the retelling
  calls, so the router does not bill them to `news-evaluator`.
- `IMAGE_PROVIDER` (default `openrouter`), `IMAGE_MODEL` (default
  `openai/gpt-image-2.5-sunburst`, owner's pick 2026-09-18) — image generation for items
  with zero pictures.
- `IMAGE_CHECK_PROVIDER` (default `openrouter`), `IMAGE_CHECK_MODEL` (default
  `z-ai/glm-5.3-flash` since 2026-09-18: it matched GPT on every real photo and both junk
  samples in the live comparison, at ~1/20 of the price; before that codex-oauth
  `gpt-5.6-terra`) — the vision check of downloaded pictures; empty provider turns it off.
  The `low` reasoning effort is spelled per provider (`evaluator.reasoning_params`).
- `DUPLICATE_CHECK_PROVIDER` (default `openrouter`), `DUPLICATE_CHECK_MODEL` (default
  `z-ai/glm-5.3-flash`) — the repeat check after the retelling; empty provider turns it off.
  A repeat is stored with `status = 'duplicate'`, `duplicate_of` = the original's news id and
  the model's reason in `error`; no pictures are fetched for it.

## publisher.py

Takes prepared news (`prepared_item.status = 'prepared'`) and posts each to every
configured platform, rendering the platform-specific format from the stored markdown. No
model calls. Reads only the evaluator's own DB. A `(news_id, platform)` send is recorded
in `publication`; a re-run skips platforms already `ok` and retries only failures. When
all enabled platforms are settled the item is marked «Опубликовано».

Platforms — each turns on only when its secret is present, otherwise it is skipped (so the
timer runs harmlessly until at least one is configured):

| Platform | How | Required config |
|----------|-----|-----------------|
| `wildcar_org` | writes the page (tags in its YAML front matter, rendered by the Material tags plugin) + pictures into the content dir, regenerates the section index and the Dzen RSS feed, touches the rebuild marker, waits until the page is live (see below) | `WILDCAR_ORG_BASE_URL`; `WILDCAR_ORG_CONTENT_DIR`, `WILDCAR_ORG_SECTION`, `WILDCAR_ORG_WAIT_SECONDS` |
| `telegram` | `sendPhoto` + HTML caption to @posinus, capped at `TG_TEXT_LIMIT` (1500 — the Дзен autopublisher drops longer posts) and Telegram's own 1024 for photo captions, both counted on the VISIBLE text; a truncated caption links to the full text on wildcar.org | `TELEGRAM_BOT_TOKEN`; `TELEGRAM_CHAT_ID` (default `-1003795927410`), `TELEGRAM_CHANNEL_USERNAME`, `TG_TEXT_LIMIT` |
| `site` | wildcar.ru on Эгея: login → upload of EVERY picture → `note-process` → `note-publish` → verify. The note mirrors the wildcar.org page (lead picture, text, the rest with captions on the line under the picture); the tags field carries the item's tags, prefixed by `EGEYA_TAGS` when set (empty by default) | `EGEYA_PASSWORD` (login `EGEYA_LOGIN`, default `wildcar`); `EGEYA_BASE_URL`, `EGEYA_TAGS` |
| `vk` | community wall: `wall.post` from the group, with a photo upload (`photo`) or a link card (`link`) | `VK_ACCESS_TOKEN` **and** `VK_GROUP_ID`; `VK_API_VERSION`; `VK_POST_MODE` |

Every post — news and the picture of the day alike — ends with the standing footer: «Хотите
ежедневно видеть хотя бы одну хорошую новость? Подпишитесь:» and the four channels in the
owner's order (2026-09-10): Telegram (`TELEGRAM_CHANNEL_USERNAME`), Дзен (`DZEN_CHANNEL_URL`,
default `https://dzen.ru/posinus`), ВКонтакте (`VK_COMMUNITY_URL`, default
`https://vk.com/positivenus`), wildcar.org (`WILDCAR_ORG_BASE_URL`). An empty address drops
the channel. Telegram gets the names as links, VK names plus addresses in plain text, the
Дзен feed text links, and wildcar.org and wildcar.ru a row of 40-px logos —
`/assets/logos/{telegram.svg,dzen.png,vk.svg,wildcar.png}` in the wildcar-site repo (official
Telegram SVG, the VK glyph from Simple Icons, the Дзен favicon, the community avatar);
wildcar.ru gets them as raw HTML with absolute wildcar.org URLs (Neasden keeps HTML tags as
they are — checked on a draft on 2026-09-10; a draft is removed with
`/@actions/note-delete/`, note-id + token). On both sites the Дзен logo links to
`https://wildcar.org/dzen/` (a meta-refresh page in the wildcar-site repo, `docs/dzen/`)
rather than to dzen.ru: RU AdList, the default Russian list of uBlock Origin, AdBlock Plus
and the Yandex Browser blocker, carries `~dzen.ru,~sportsdzen.ru##[href*="https://dzen.ru"]`,
so every element linking to dzen.ru is hidden on any other site — the owner saw three logos
out of four (2026-09-10; the image itself was served fine). Telegram, the VK text and the
Дзен feed keep the direct address. Pages already published keep the footer they went out
with.

`wildcar_org` runs first in the platform order on purpose: a truncated telegram caption
links to the full text there, so within one run the page should already be live.

Дзен today: the channel is mirrored from telegram by Дзен's own autopublisher, hence the
1500-char cap on telegram posts. The RSS route below is the long game — Дзен lets a
channel transmit its site RSS only past 10 subscribers; once that is on, the telegram
mirror (and with it the cap) can be reconsidered.

### wildcar.org and Дзен

wildcar.org is a static MkDocs site built from `~keeper/repo/wildcar-site` into
`/var/www/wildcar.org` **on this host**. The publisher cannot run MkDocs (different user,
different venv), so the handshake goes through files:

1. `publish_wildcar_org` writes `news/<news_id>/index.md` plus the pictures into
   `WILDCAR_ORG_CONTENT_DIR` (default `/var/lib/posinus/wildcar-org`), regenerates
   `news/index.md` (the section index), `news/.nav.yml` and `news/rss.xml` from the own
   DB, and touches `rebuild-wildcar-org` in the request mailbox.
2. `posinus-wildcar-org-build.path` sees the marker and starts
   `posinus-wildcar-org-build.service` (user `keeper`, `SupplementaryGroups=posinus`),
   which runs `deploy/wildcar-org-build.sh`: rsync the content into the site checkout
   (`docs/news/`, gitignored there) and `mkdocs build` into `/var/www/wildcar.org`.
3. The publisher polls `https://wildcar.org/news/<news_id>/` for up to
   `WILDCAR_ORG_WAIT_SECONDS` (90) and only then reports the platform `ok`.

The hand-edited part of the site — «Интересное» (`docs/interesting/`, the owner's articles,
one folder per article), the static pages, `hooks/`, `overrides/`, `mkdocs.yml` — is rebuilt
by the same unit, but nothing in the pipeline knows when it changes. So
`posinus-wildcar-org-watch.timer` (every 2 minutes, user keeper, `SupplementaryGroups=posinus`)
runs `deploy/wildcar-org-watch.sh`: when something there is newer than the last build (the
mtime of `/var/www/wildcar.org/sitemap.xml`, which mkdocs writes last) and nothing has changed
in the last 90 seconds (a folder being copied in is half there), it touches the same marker
and the .path unit builds. `docs/news` and `docs/kartina` are pruned: the build itself rsyncs
them. Since 2026-09-11 the home feed shows the articles too (site hook `hooks/feed.py`).

Everything under `news/` in the content dir is regenerated on retries, so a
half-finished run heals itself. Unlike the other platforms nothing is "sent": deleting a
page means deleting its directory from the content dir and touching the marker.

The site itself (restyled 2026-09-10 at the owner's request, wildcar-site repo): the home
page is a **feed** of the latest 30 publications from `news/` and `kartina/` together,
newest first, rendered at build time by the site's MkDocs hook `hooks/feed.py` — so every
publication refreshes it through the same rebuild. The hook sorts by the `date` field the
publisher and daypic write into each page's front matter (ISO 8601 with offset; pages
written before 2026-09-10 have none and fall back to their mtime, which `rsync -a`
preserves — never rewrite an old page without restoring its mtime), takes the H1, the first
picture and the first plain paragraph for the card, and also sets each page's meta
description and `og:image` (`overrides/main.html`), so VK and Telegram can draw a link card
with the picture. Sections: «Позитивные новости» (`news/`), «Картина дня» (`kartina/`),
«Интересное» (`docs/interesting/`, the owner's own articles, listed by the same hook),
«О проекте», «Контакты» (the four channels). The look follows the VK cover (peach, rose,
lavender, plum; `docs/assets/stylesheets/posinus.css`); the footer carries the four channel
logos via `overrides/partials/social.html`. Дзен links on the site go through
`/dzen/` (see the footer note above).

**Дзен has no posting API** — it polls `https://wildcar.org/news/rss.xml` (every 2–5
minutes) once the feed is connected in the channel settings, which Дзен allows past 10
subscribers; until then the channel mirrors telegram via Дзен's autopublisher. The feed
carries the last 30 items with the full text in `content:encoded`, absolute picture
URLs, and the fields Дзен requires (title without a trailing period, link, guid,
RFC-822 pubDate, category). There is no `dzen` platform in the `publication` table
either way. Дзен ignores items older than 7 days and treats a changed `guid` as a new
post — the guid is the page URL, which never changes.

Pacing and robustness (config):

- `PUB_BATCH` (default 1) — max **new** items started per run. Retries of already-public
  items are not limited by this.
- `PUB_SLOTS` (default `09:00,11:00,13:00,15:00,17:00,19:00,21:00,23:00`, in
  `PUB_WINDOW_TZ`) — the slot grid a **new** item appears on, since 2026-08-03. Each slot
  takes exactly one fresh item, runs until the next slot (the last until midnight), and a
  run that missed the exact minute still posts inside the slot. The timer fires exactly on
  these times, so keep the unit and the variable in step. Empty or unparsable slots fall
  back to the interval below.
- `PUB_MIN_INTERVAL_MINUTES` (default 120) — the fallback pacing when the grid is off: a
  **new** item is published at most this often, measured from the last successful post to
  any platform. Finishing an already-public item on its remaining platforms is never
  throttled (it is the same news).
- `MEDIA_DIR` — where the preparer put the images; the publisher uses it to find an
  illustration whose stored absolute path no longer exists.
- `PUB_MAX_ATTEMPTS` (default 8) — a failing platform is retried this many times, then
  given up on; the item is finalized «Опубликовано» best-effort with whatever platforms
  succeeded. This is why a broken platform can never block the rest of the queue.

- `PUB_WINDOW_START` / `PUB_WINDOW_END` / `PUB_WINDOW_TZ` (default `09:00`, `23:00`,
  `Europe/Moscow`) — the fallback window when the grid is off: a **new** item only appears
  inside these local times; a post at 03:40 is lost reach. A start later than the end wraps
  past midnight; an empty start switches the window off. Retries of an already-public item
  ignore the window, and notify uses it for the silent-day check either way.
- `REQUESTS_DIR` (default `/var/lib/posinus/pipeline/requests`) — the request mailbox, see
  below.

The service exits 0 even when some platform sends failed (they are recorded and retried),
so systemd does not flip to `failed` on transient errors.

### The stop cock and the request mailbox

`REQUESTS_DIR` is a directory the web UI can write to (owner `posinus-pipeline`, group
`posinus`, mode 2770 — `deploy/install.sh` creates it). It carries two things.

**`pause` — the stop cock.** While the file exists the publisher sends nothing at all, not
even a retry of a half-published item, and the queue simply grows. Lines inside:

```text
until=2026-07-25T23:00:00+03:00
reason=день траура
```

`until` is optional: without it the pause holds until the file is removed. The publisher
deletes the file itself once `until` has passed. A file it cannot read, or one with an
unparsable `until`, counts as an active pause — a safety catch that fails towards «send» is
not a safety catch. Written by hand:

```bash
sudo -u posinus tee /var/lib/posinus/pipeline/requests/pause <<'EOF'
reason=разбираемся с площадкой
EOF
```

**`run-evaluator` / `run-preparer` / `run-publisher` / `run-evaluator-backfill` — run now.** A
`posinus-<name>-run.path` unit watches for the file and starts the matching service within a
second; the service removes the file in `ExecStartPre` before doing any work, so the path unit
does not retrigger and a second click during a run is ignored by systemd. This is how the
operator UI runs a service without sudo and without a second job queue.

`posinus-apply-edits.service` has no timer either: `posinus-apply-edits-run.path` watches for
`edit-*.json` and runs `apply_edits.py`, which reads each request, applies it and removes the
file itself (no `ExecStartPre` here — deleting the requests up front would lose the edits).

`posinus-takedown.service` works the same way for `takedown-*.json`, the «Снять новость»
button on «Эфир → Вышло»: `takedown.py` deletes the post on every platform where the item is
`ok` (Telegram `deleteMessage`, VK `wall.delete` with the VK ID token, wildcar.ru
`/@actions/note-delete/`, the wildcar.org page plus an index/RSS rebuild) and flips each
row to `removed`. A platform that refuses stays `ok` with «снять не удалось: …» in `error`.
New units, so the owner reruns `deploy/install.sh` once. Contract: SPEC «Снятие новости».

`posinus-evaluator-backfill.service` has no timer: it exists only for that last request file.
It runs `evaluator.py --backfill --rescore-all`, which re-applies the selection thresholds in
force to every news item already scored and writes a correcting event only where the verdict
changed. No model calls, so a full recomputation of the corpus costs seconds and no money.

### VK: the token type matters

Wall posting needs a **classic user access token** of a group admin (the token string
starts with `vk1.`, scope `photos,wall,groups`). The other token types are dead ends, and
each fails with its own error code — worth knowing so the code tells you which mistake you
made:

- **community** token (the one the community admin page hands you, so the easy wrong turn)
  → `photos.getWallUploadServer` error 27 "method is unavailable with group auth" — no photo
  upload, full stop (others confirm it in 2026 even with the photos right set,
  VKCOM/vk-api-schema#242). `wall.post` answered 214 "Access to adding post denied" here in
  July 2026. A fresh key probed on 2026-09-10 carries photos, docs, messages, **wall**,
  manage, stories, market (the docs page lists no `wall` right for community keys, the API
  disagrees), and `wall.post` with `attachments=<url>` got as far as the link check: error
  100 «link_photo_sizing_rule. No photo given», i.e. VK could not picture the wildcar.ru
  front page. Article pages on wildcar.ru carry `og:image` (Эгея sets it from the first
  picture); wildcar.org pages carry none — a link card must point at wildcar.ru.
- **VK ID** token (string starts with `vk2.a.`, issued by the `id.vk.ru` OAuth 2.1 / PKCE
  flow — i.e. "Log in with VK") → error 1051 "method is unavailable with current profile
  type". It authenticates a person; it does not call VK API methods at all.

Getting a classic token is the awkward part in 2025+: VK ID no longer mints API-capable
tokens for freshly created apps, and the old `oauth.vk.ru` endpoint rejects apps created on
`id.vk.ru`. The route that still works is the legacy implicit flow through a grandfathered
app_id — Kate Mobile (`2685278`) — authorized in a browser by the group admin. It returns a
non-expiring `vk1.` token that `wall.post` and `photos.*` accept:

    https://oauth.vk.ru/authorize?client_id=2685278&scope=wall,groups,photos,offline&response_type=token&display=page&redirect_uri=https://oauth.vk.ru/blank.html&v=5.199

The token lands in the address bar after the redirect to `blank.html`. Put it in
`VK_ACCESS_TOKEN` (with `VK_GROUP_ID`, the positive numeric id). It is broad-scoped and
long-lived — treat it like a password, keep it only in the env file.

**Dead since 2026-09-08 ~11:00 UTC.** VK started metering API calls per application on
2026-09-07 (a monthly quota, 100M for verified partners, paid access for third parties) and
cut Kate Mobile off the next day: every method called with a token of app_id `2685278` —
`users.get` included — answers `9 Flood control`, whatever the User-Agent, API host
(`api.vk.ru`/`api.vk.com`) or version. Not our traffic (publisher and daypic together make
~50 calls a day; the last successful post was wall-233237778_418 at 10:01 UTC, the first
refusal 12:02 UTC, nothing unusual in between) and not the host: token-less
`utils.getServerTime` passes from the same IP. A token re-issued through the same app_id
shares the same exhausted quota. The current method docs list `wall.post` and
`photos.getWallUploadServer` for user tokens only, with the `wall` and `photos` rights
«выдаются в исключительных случаях» by request to devsupport@corp.vk.com.

`tools/vk_probe.py` tells what a given key can still do: does the API answer at all, which
rights the key carries, can it upload a wall photo, can it `wall.post` — tested with a
POSTPONED post carrying a link attachment, deleted right after, so subscribers see nothing.
Run it as any user; it asks for the key at a prompt (or takes `VK_PROBE_TOKEN`) and never
prints it:

    VK_GROUP_ID=233237778 python3 /opt/posinus/pipeline/tools/vk_probe.py

**The working recipe since 2026-09-10: a community key in link mode.** Create the key in the
community: Управление → Дополнительно → Работа с API → Ключи доступа → Создать ключ, tick
«фотографии» and «управление сообществом», confirm in the app or by SMS. Probed on
2026-09-10, such a key carries photos, docs, messages, wall, manage, stories, market and:

- `wall.post` from the group passes with plain text and with a URL inside the text (VK
  builds the card from the first URL; wildcar.ru pages carry `og:image`, wildcar.org pages
  do not);
- `wall.post` with `attachments=<url>` fails with 100 «link_photo_sizing_rule. No photo
  given» even for a page with a large `og:image` — the attachment form wants a photo id the
  key cannot obtain;
- `photos.getWallUploadServer` fails with 27, so no photo posts;
- `wall.delete` fails with 27 too: whatever the probe posts stays in «Отложенные» until an
  admin removes it by hand.

- the link card such a key gets stays without a picture: VK fetches one only through
  `wall.parseAttachedLink`, which answers 27 too (post 422 of 2026-09-10 carries VK's
  generic «Пост из ленты ВКонтакте» placeholder as its og:image);
- **no photo reaches the wall by any other route either** (all tried 2026-09-10): a photo
  saved through `photos.getMessagesUploadServer` + `saveMessagesPhoto` — bound to a dialog and
  owned by that user (post 425), or peerless and owned by the community itself (post 426) —
  is accepted by `wall.post` and dropped from the post without a word (the post page's
  `og:image` is VK's «Пост из ленты» placeholder; posts with real photos carry the photo
  there). `attachments=<url>` fails with 100 «link_photo_sizing_rule. No photo given» for
  every host (wildcar.ru, t.me, Wikipedia): the attachment form wants the photo that
  `wall.parseAttachedLink` produces, and that method answers 27. `docs.getWallUploadServer`
  answers 15 «User can't upload docs to this group» (the community has no Документы section;
  an image document would show as a file card anyway). `stories.getPhotoUploadServer` does
  work — a story, not a wall post. A direct image URL does not help either: as
  `attachments=` it is the same 100, in the text it stays a bare link (post 428) — the web
  client turns such a link into a photo because it acts as the logged-in ADMIN (post 426,
  edited by hand), and `wall.edit` answers 27 for the key, so that cannot be scripted.
- VK's photo upload servers answer a PNG with an empty `photo` every time (3 of 3; JPEGs
  pass), so the adapter re-encodes anything that is not a JPEG through ffmpeg first — that
  empty `photo` is also what the «upload server returned no photo» errors of August–September
  were. It matters again the day a user token is back.

So with a community key the live setting is `VK_ACCESS_TOKEN=<community key>`,
`VK_POST_MODE=link`, `VK_GROUP_ID` as before: the publisher uploads nothing, opens the post
with the direct URLs of the pictures on wildcar.org (one per line — the admin editing the
post by hand turns them into photos through the web client, PNG included; the API cannot)
and writes «На сайте: <wildcar.ru page>» before the source line. Both come from its own
`publication` (`daypic_publication` for the picture of the day), read right before each
send — the sites go before VK in the platform order, so the pages are already there.
Without any page of ours the post still goes out, with a warning and without the links. `VK_POST_MODE=photo` with such a key fails on
the first upload with a hint to switch. Pictures come back only with a user token that
carries `wall` and `photos`.

**The road to a user token in 2026**: VK closed the legacy Implicit and Authorization Code
flows on 2024-06-25; a user token now comes only from an application in the VK ID cabinet
(id.vk.ru → Мои приложения; login through VK Бизнес ID, the business profile must be
confirmed within 60 days or the app is blocked) via OAuth 2.1 + PKCE. Basic rights come with
the app, `phone` after the business confirmation, and `wall`, `photos` & co. «в исключительных
случаях» by a request to devsupport@corp.vk.com naming the application and the use case.
Access tokens live an hour and roll over through a refresh token (exchange and refresh at
`POST https://id.vk.ru/oauth2/auth`; a confidential app also sends its `service_token` and
only from its declared server IP). Limits since 2026-09-07: 10 000 API calls a month for a
new unverified profile, 100 000 000 after verification — we make ~1 500. The redirect page
`https://wildcar.org/auth/vk-id/` (a script-free HTML file in the wildcar-site repo, as VK
demands) is live; `tools/vk_id_auth.py` produces the authorize URL (`url --client-id …`),
trades the landing URL for tokens (`exchange`), rolls them over (`refresh`) and shows what
the token can do (`probe`) — its store defaults to `~/.posinus-vk-id.json`, mode 0600; on
the server it is `/var/lib/posinus/pipeline/vk-id.json`, owned by the service user, and
every subcommand runs as that user with `pipeline.env` sourced.

Done on 2026-09-10 with the owner's application **54692110** («Позитивные новости», Web,
confidential, IP 208.92.227.90): the authorize page accepts `scope=wall photos groups`
before the rights are approved, but the token comes back with `vkid.personal_info` only.
The exchange of a confidential app fails with `invalid_grant: service_token is missing`
until `VK_ID_SERVICE_TOKEN` («Сервисный ключ доступа» from the app cabinet) is in the env —
the tool sends it in the request body, for `exchange` and `refresh` alike; both work. With
that token `users.get` and `groups.getById` answer, `account.getAppPermissions` is 1051 (not
for VK ID tokens) and `photos.getWallUploadServer` is 15 «cannot be called with current
scopes». The request for `wall` and `photos` is drafted in `docs/vk-id-devsupport.md`.
On 2026-10-14 devsupport granted the rights and the owner logged in again (a token keeps the
scope it was issued with, so the old one and its refresh would never gain them): the scope is
`photos wall vkid.personal_info`, `account.getAppPermissions` 8196 and
`photos.getWallUploadServer` answers for the group; `refresh` keeps the scope; `groups` was not
granted. The publisher reads the store from `VK_ID_STORE` and rolls the token over itself
(`publisher.vk_id_token`, atomic rewrite under `vk-id.json.lock`); the photo mode posts with
it, the link mode and the daypic story keep the community key `VK_ACCESS_TOKEN`.

Or blank `VK_ACCESS_TOKEN` to disable VK: the items settle on the remaining platforms at
once, without the 8 retries, and the `platform:vk` / `daypic-platform:vk` alarms stop. A
failing VK does not hold up Telegram or the sites — it is retried `PUB_MAX_ATTEMPTS` times
and given up on.

## daypic.py

«Картина дня»: once a day (per slot) the script asks the router's chat model for one
JSON reply — an image prompt built from the current date and a random style, plus a
short Russian description of the day's holidays — draws the picture TWICE from that
prompt (`generate_image`, default `openrouter` / `openai/gpt-image-2.5-sunburst`: vertical
`1024x1536` for telegram, horizontal `1536x1024` for the sites and VK — on OpenRouter the
frame is sent as `aspect_ratio` `2:3`/`3:2` with `output_format: jpeg`) and posts it to all five platforms:
wildcar.org (its own section, `DAYPIC_WILDCAR_SECTION`, default `kartina` — the build
script syncs it alongside news), telegram, the Эгея site (its own tags,
`DAYPIC_SITE_TAGS`), the VK wall and — since 2026-09-10 — a VK community story (`vk_story`,
`DAYPIC_VK_STORY=1` by default, on whenever VK is): the vertical picture full-screen for 24
hours with a «Подробнее» button to the wildcar.ru page, through `stories.getPhotoUploadServer`
+ `stories.save`, which a community key may call. That is where the picture lives on VK while
the wall post is text (see «VK: the token type matters»). The adapters and secrets are the
publisher's; `vk_story` is daypic-only, the news publisher never lists it. Every post carries
«<title слота> · <дата по-русски>» plus the description.

The slots (prompt, system prompt, style list, caption, local generation time, model
hints, the two sizes) live in the CRAWLER database — `exchange_daypic_slot`, edited on
the operator's «Картина дня» page — and are read here read-only, like the selection
profile. No table, no enabled slot, no run: the timer idles harmlessly until the
operator switches a slot on. The seeded `day` slot starts off.

Results live in the own DB: `daypic_item` one row per (day, slot) — style, the exact
prompt and description used, both files, models, attempts — and `daypic_publication`
per platform, idempotent like `publication`. The vertical file lands in `DAYPIC_DIR`
(`/var/lib/posinus/pipeline/daypic`) as `<YYYY-MM-DD>-<slot>.<ext>` (`-wide` for the
horizontal one): a stable name the owner's bot (ort_bot, where this feature came from)
can pick up on its own schedule.

**The pickup contract is the manifest**, `<YYYY-MM-DD>-<slot>.json` in the same
directory — that is what an outside consumer reads, not the directory listing:

```json
{
  "day": "2026-08-10", "slot": "day",
  "title": "Картина дня · 10 августа 2026",
  "caption": "Сегодня День строителя …",
  "vertical": "2026-08-10-day.jpg", "wide": "2026-08-10-day-wide.jpg",
  "style": "low-poly", "image_model": "gpt-image-2",
  "generated_at": "2026-08-10T05:06:12+00:00"
}
```

`vertical` and `wide` are bare file names in that same directory (`wide` may be
`null`). The manifest is written last and renamed into place with `os.replace`, so
its presence means today's issue is complete and its absence means «not yet» — that
is the whole handshake, and it is why a consumer should poll for the manifest rather
than guess a file name. Guessing does not work: the extension is not fixed (a heavy
PNG is re-encoded to JPEG and the original deleted, so `<day>-<slot>.png` can exist
for a second and vanish), and the day's description lives in the pipeline's own
database, which nothing outside the pipeline may read.

Reading it needs group `posinus`: `/var/lib/posinus` and its `pipeline/` are
`drwxrws---`, and the daypic directory grants the group `r-x` by ACL. The precedent
for a keeper-owned consumer is `posinus-wildcar-org-build.service` — `User=keeper`
plus `SupplementaryGroups=posinus`. That group also carries read/write on the crawler
database, so a narrower ACL (traverse on the two parents, read on `daypic/`) is worth
preferring for a consumer that only wants the picture.

Gotchas:

- the slot owns the chat call: provider, model, `chat_reasoning_effort` and
  `chat_web_search`. With search on (the `day` slot runs OpenRouter `openai/gpt-5.6-sol`,
  reasoning `medium`, since migration `0018` on 2026-09-18; codex-oauth `gpt-5.5`, later
  `gpt-5.6-sol`, before that) the prompt scaffolding also tells the model in words to look
  the date up, Russian holidays first. The effort is spelled per provider
  (`reasoning: {effort}` on OpenRouter, `reasoning_effort` on codex-oauth). Editing any of it is an operator action on the
  web page, not a deploy;
- the style is random but never repeats within the slot's current month (checked
  against `daypic_item`); when the list runs out, any style goes;
- **the orientation must be in the prompt, not only in the params**: codex-oauth
  drops the requested size (the first issue went out with a landscape picture in
  telegram because of it — see `../../AGENTS/ENV.md`); OpenRouter honours
  `aspect_ratio` (verified 2026-09-18). `ORIENTATIONS` prepends one sentence per
  rendition, and the saved PNG or JPEG is measured afterwards: a mismatch logs
  «asked for a vertical frame, got 1536x1024» and still publishes;
- a failed generation retries on the next 15-minute timer run, at most
  `DAYPIC_MAX_ATTEMPTS` (4) per day — generation costs money and a broken day must end.
  Only the vertical picture gates the issue: a failed horizontal one logs, and the
  platforms take the vertical file instead;
- the stop cock (`pause`) holds daypic entirely, generation included;
- the timer fires every 15 minutes but a slot generates once per local day, after its
  `generate_at` (`DAYPIC_TZ`, Moscow by default). The frequent timer is the catch-up
  after downtime;
- the `run-daypic` mailbox request (the page's «Прогнать сейчас») lifts the
  generate_at gate for that pass: the script itself consumes the file — the unit has
  no ExecStartPre rm, unlike the other services — and seeing it is how it knows a
  human meant «сейчас». The one-issue-per-day rule still holds;
- `--dry-run` prints the prompt and the description (one cheap chat call) and never
  spends an image call; `--slot day --ignore-time` checks a slot by hand without
  waiting for its hour; `--day YYYY-MM-DD` makes the issue for another local day — the
  operator's «перерисуй за 5 сентября» after an outage: the prompt asks about that
  date, title and file names carry it, and both the time gate and the attempts cap are
  lifted because a human asked. A day already published is left alone (used first on
  2026-09-06 for the two issues lost to the gpt-5.4 retirement);
- files older than `DAYPIC_KEEP_DAYS` (90) — both renditions and the manifest — are
  deleted by retention.py; rows stay and the gallery says «файл удалён по сроку».

## Router refusals

Since 2026-11-26 model-router-mcp serves a project: one `mrp_…` token for all of posinus, a
list of granted provider/model pairs and, later, a monthly limit. `evaluator.call_tool` tells
two kinds of failure apart:

- an outage or a provider error is `McpError`, handled as before: the item stays in its queue,
  the lenient checks let it through. A broken connection is one of these too, whether it was
  refused, reset, timed out or cut in the middle of the answer (`IncompleteRead`);
- a refusal of the project (`unauthenticated`, `project_suspended`, `operator_only`,
  `model_not_allowed`, `outside_perimeter`, `limit_exceeded`) is `RouterRefused`, read from
  the HTTP error envelope or from the `[code=…]` tail of an MCP tool error. It is not an
  `McpError` on purpose, so no lenient path swallows it.

A refusal stops the evaluator, preparer or daypic run at the first call. Nothing is recorded
against the item or the day, the run row closes as `failed` with the reason in Russian and
`router_refused` / `router_answer` in its counters, the script exits with code 3, and
`notify.py` sends «Роутер моделей отказал проекту…». The only way out is the router's
operator: a new token, the model added to the grant, the limit raised. `provider_busy` (503)
is a queue, not a refusal: the next timer run is the retry.

Before pinning a new model (env, a daypic slot, the crawler's translation), have it granted,
then check:

```bash
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
  python3 /opt/posinus/pipeline/tools/router_check.py --also deepseek/deepseek-v4-pro'
```

It calls `get_project` only (no model call) and prints every pinned pair as granted or not.

## notify.py

Two timers, one script. `posinus-notify.timer` runs `notify.py` hourly and sends an alarm only
for a platform that failed at least three times within a day and has accepted nothing since (a
platform whose newest `ok` row is younger than its newest `error` row is working; the failed rows
are items given up on — on 2026-09-11 the dead token's rows raised «ВКонтакте не принимает посты»
19 hours after the last refusal, 11 accepted posts later), a full day with no post inside an open window,
a queue empty for three days, a «Картина дня» whose generation gave the day up (the slot's
latest `daypic_item` is `error` with `DAYPIC_MAX_ATTEMPTS` attempts and no older than
yesterday — a still-retrying failure is not an alarm, a slot switched off after a bad morning
is not one forever), a platform refusing the picture three times within a day, under the
same «accepted nothing since» rule, or a run the model router refused (the latest finished
evaluator, preparer or daypic run within a day carries `router_refused`; one alarm per code,
gone by itself after the first accepted run).
`posinus-notify-digest.timer` sends one sentence at 09:00 Moscow time, with «Не вышла:
Картина дня» appended when yesterday's issue did not go out. The same alarm is not repeated
within 12 hours (`notification` table). The daypic tables belong to `daypic.py`; when they do
not exist yet, notify simply has nothing to say about the picture.

`NOTIFY_CHAT_ID` is the owner's own chat — never the public channel, because this carries
diagnostics. With it empty nothing is sent at all, which is the safe default. `--dry-run` builds
the message and logs it without sending.

## Operational commands

```bash
# status of all three timers
systemctl list-timers 'news-*.timer'

# recent logs
sudo journalctl -u posinus-preparer.service -n 50
sudo journalctl -u posinus-publisher.service -n 50

# run one batch right now
sudo systemctl start posinus-evaluator.service
sudo systemctl start posinus-preparer.service
sudo systemctl start posinus-publisher.service

# preview without side effects (env must be loaded for tokens / enabled platforms)
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
  python3 /opt/posinus/pipeline/publisher.py --dry-run --news-id N'

# publish one specific item now, ignoring the rate limit
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
  python3 /opt/posinus/pipeline/publisher.py --news-id N'

# inspect state
sudo python3 - <<'PY'
import sqlite3
c = sqlite3.connect('/var/lib/posinus/pipeline/evaluator.sqlite3'); c.row_factory = sqlite3.Row
for r in c.execute("SELECT status, COUNT(*) n FROM prepared_item GROUP BY status"):
    print(r['status'], r['n'])
for r in c.execute("SELECT news_id, platform, status, attempts FROM publication ORDER BY updated_at DESC LIMIT 10"):
    print(r['news_id'], r['platform'], r['status'], 'attempts=' + str(r['attempts']))
PY
```

```bash
# how the chat and decision-model final checks compare (shadow mode)
sudo -u posinus-pipeline python3 /opt/posinus/pipeline/evaluator.py --shadow-report
```

Edits to `/etc/posinus/pipeline.env` apply on the next timer run — no
restart, no redeploy.

## Tuning

- More or fewer issues per day: `PUB_SLOTS` (and retime the timer's OnCalendar to match).
- Drain a backlog quickly: blank `PUB_SLOTS` and lower `PUB_MIN_INTERVAL_MINUTES` temporarily.
- Silence a persistently failing platform sooner: lower `PUB_MAX_ATTEMPTS`, or blank its
  secret to disable it.
