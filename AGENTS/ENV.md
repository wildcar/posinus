# Environment

Host facts, tools, credential pointers and the command cheat-sheet. One machine runs
everything. Update whenever a new tool, credential or host quirk is learned.

Per-service operational detail lives closer to the code: `pipeline/docs/services.md` for the
pipeline units, timers and their gotchas; `docs/deployment.md` for the full install.

## Host

- **Dev**: Linux (kernel 6.8), bash, user `keeper`, repository at `/home/keeper/repo/posinus`.
- **Prod**: the same machine. Checkout at `/opt/posinus`, config in `/etc/posinus`, shared
  state in `/var/lib/posinus`, crawler logs in `/var/log/posinus`.
- The crawler also supports Windows for development; `crawler/scripts/install.ps1` and
  `register-windows-tasks.ps1` exist for that. CI covers Ubuntu and Windows.
- `/home/keeper` is `750`, so service users cannot read the repository. Prod runs from
  `/opt/posinus`, never from the home checkout.

## Service accounts

| Account | Belongs to | Runs |
|---|---|---|
| `posinus` | group `posinus` | `posinus-web.service`, `posinus-worker.service` |
| `posinus-pipeline` | own group + supplementary `posinus` | the three pipeline timers |

The `posinus` group is what grants access to the crawler database. Clients run with
`umask 0007` so the SQLite `-wal` and `-shm` sidecars stay group-accessible.

`keeper` is deliberately NOT in that group: joining it would hand every keeper process
read/write on the crawler database. Where a keeper-owned consumer needs one thing from
the pipeline's state, it gets a narrow ACL instead. Live example (2026-08-09, so the
owner's `@wildaiapi_bot` can pick the daily picture up at 08:00):

```bash
sudo setfacl -m u:keeper:--x /var/lib/posinus /var/lib/posinus/pipeline
sudo setfacl -m u:keeper:r-x /var/lib/posinus/pipeline/daypic
sudo setfacl -d -m u:keeper:r-- /var/lib/posinus/pipeline/daypic   # new files inherit it
sudo setfacl -m u:keeper:r-- /var/lib/posinus/pipeline/daypic/*    # the ones already there
```

Traverse on the two parents lets keeper walk in without listing them; `posinus.sqlite3`
stays unreadable. The other precedent for the same problem is a systemd unit taking the
group for one process: `posinus-wildcar-org-build.service` runs `User=keeper` with
`SupplementaryGroups=posinus`, which is broader and fine there because it writes the
site content the pipeline produced.

## Tools

- git; commit identity `wildcar <wildcar@mail.ru>`; GitHub push via `gh` (account `wildcar`).
- Python `>=3.12,<3.15`. The crawler venv lives at `/opt/posinus/crawler/.venv`; the pipeline
  uses `/usr/bin/python3` directly.
- Playwright Chromium at `/var/lib/posinus/playwright`, installed with `--with-deps`.
- ffmpeg at `/usr/bin/ffmpeg` (distro package): `preparer.shrink_image` shells out to it
  to re-encode heavy illustrations — the one non-Python binary the pipeline depends on.
- model-router-mcp: MCP server for model access, unit `model-router-mcp.service`, Streamable
  HTTP endpoint `http://127.0.0.1:8088/mcp/`, deployed at `/opt/model-router-mcp`, sources at
  `~/repo/model-router-mcp`. Registered deepseek models: `deepseek-v4-pro`, `deepseek-v4-flash`. DeepSeek retired `deepseek-chat` and `deepseek-reasoner` around 2026-07-25 and its API now rejects both names; `bootstrap.py` in model-router-mcp still seeds the retired pair, so the working entry is a manual registry row.
- Decision model in the router (since 2026-09-21): tool `decide` (task `text-to-decisions`,
  OpenRouter `POST /systemone`), registry rows `typesafe/jev-1.13` and the alias
  `~typesafe/jev-latest` (the reply's `served_model_id` names the dated release). Input
  tokens only are billed, $0.042 per M, ~0.25 s. Text only, no images; 64k-token context.
  The pipeline's final check uses it in `decide`/`shadow` modes.
- wildcar.org: static MkDocs (Material) site served by nginx from `/var/www/wildcar.org` on
  THIS host (vhost `web.wildcar.org`; hel-vps terminates TLS for `wildcar.org` and proxies
  here). Sources at `~/repo/wildcar-site`, venv `~/.venvs/mkdocs`, built by keeper. The
  pipeline's `wildcar_org` platform writes news into `/var/lib/posinus/wildcar-org` and
  `posinus-wildcar-org-build.service` (user keeper + group posinus) rsyncs and rebuilds; the
  news RSS at `https://wildcar.org/news/rss.xml` feeds Дзен.

## Credentials & secrets

- Router token: since 2026-11-26 18:18 UTC the router takes a PROJECT token only (`mrp_…`,
  model-router-mcp ADR-0011). The operator issues it in the router's console under «Проекты»;
  it is shown once and the router keeps only its hash, so it cannot be read back from
  anywhere. One token for all of posinus: the crawler reads it as
  `POSINUS_ROUTER_AUTH_TOKEN` (`/etc/posinus/crawler.env`), the pipeline as
  `ROUTER_AUTH_TOKEN` (`/etc/posinus/pipeline.env`). The shared `AUTH_TOKEN` in
  `/opt/model-router-mcp/.env` is read by nothing, and loopback gets no pass. Never commit it.
- The project is served only the (provider, model) pairs GRANTED to it, pinned or picked.
  A pair outside the grant answers `model_not_allowed`, which stops the pipeline run that
  asked (exit code 3, run row `failed`, alarm from `notify.py`). So a new model in
  `pipeline.env`, in a «Картина дня» slot or in `POSINUS_TRANSLATION_MODEL` needs the
  operator to add it to the grant FIRST. Pairs in use on 2026-11-26: `openrouter` ×
  `z-ai/glm-5.3-flash`, `~typesafe/jev-latest`, `openai/gpt-image-2.5-sunburst`,
  `openai/gpt-5.6-sol`, and `deepseek` × `deepseek-v4-pro` (crawler translation, last
  called before 2026-09-20, so a grant filled from the recent log misses it). Compare
  grant and pins with `pipeline/tools/router_check.py` (below); it spends nothing.
- OpenRouter through the router (in use for pictures and the vision check since
  2026-09-18, when the owner switched the `codex-oauth` provider off): the adapter passes
  `reasoning: {"effort": ...}` (not `reasoning_effort`), `web_search: true` (server tool,
  then the web plugin), and on its `/images` endpoint `aspect_ratio` + `output_format`
  (`size` is ignored). Images-endpoint models (`openai/gpt-image-2.5-sunburst`,
  `meta/muse-image`, …) are absent from OpenRouter's `GET /models`, so they are MANUAL
  registry rows with capability `images_api` (`POST /api/registry/models`), and a request
  without `model_id` never reaches them — it lands on `openrouter/auto`, which answers
  with text. Chat models are adopted from the catalog
  (`POST /api/registry/catalog/openrouter/adopt`, body `{"model_ids": [...]}`); a model
  not in the registry fails with «Unknown model_id». Credits: `GET
  https://openrouter.ai/api/v1/credits` with the key from the router's `.env`.
- The `codex-oauth` provider DROPS the requested image size (learned 2026-07-30). The
  router passes `params.size` into the `image_generation` tool correctly — router
  `request_logs` 8618 asked `1024x1536` — and the picture came back 1536x1024 anyway,
  as did every other portrait request through this provider. The model driving the
  Codex `/responses` call picks the canvas itself and it reads the PROMPT: the same
  request with «Вертикальный портретный кадр, ориентация 2:3» in the prompt text
  returned a real 1024x1536. So any caller that cares about orientation must say it in
  words (`daypic.ORIENTATIONS` does); `params.size` alone is not enough. Fixing this
  inside model-router-mcp is still open.
- Codex OAuth for the router's `codex-oauth` provider (image generation): `CODEX_AUTH_PATH`
  in the router's `.env` points at `/var/lib/model-router/home/.codex/auth.json` (owner
  `modelrouter`, 0600). Since 2026-07-29 this is a SEPARATE login session, its own
  refresh-token chain distinct from keeper's `~/.codex` and hermes, so their refreshes
  cannot kill it; the owner just re-logs it in occasionally when it expires. Symptom of an
  expired credential: `HTTP 401 access_denied` on token refresh in the preparer/router
  logs — news keep publishing, only without generated pictures. Refreshing the file is the
  owner's operation. Do NOT resurrect `~/repo/openai-auth-sync` for this: the project is
  closed because syncing one token across several holders is detected by Codex and gets
  the token banned — one login per consumer is the working model.
- Platform secrets (Telegram bot token, Эгея password, VK token) live only in
  `/etc/posinus/pipeline.env`, `root:posinus-pipeline`, mode `0640`.
- Django secret key and the operator password stay out of the repository.
- Local `.env*` files are gitignored and must not be committed.

## Environments

| Env | Identifier | Account | Where used |
|-----|------------|---------|------------|
| dev | `/home/keeper/repo/posinus` | `keeper` | development, both test suites |
| prod | `/opt/posinus`, `/var/lib/posinus/posinus.sqlite3` | `posinus`, `posinus-pipeline` | live crawl, scoring, publishing |

## Commands cheat-sheet

### Dev — crawler

```bash
cd crawler
python3 -m venv .venv && .venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createoperator operator
.venv/bin/python -m waitress --listen=127.0.0.1:8000 posinus_crawler.wsgi:application
.venv/bin/python manage.py runworker
.venv/bin/python -m pytest
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
```

### Dev — pipeline

```bash
cd pipeline
python3 -m unittest discover -s tests
ROUTER_AUTH_TOKEN=... python3 evaluator.py --dry-run --limit 1
ROUTER_AUTH_TOKEN=... python3 preparer.py --dry-run --news-id N
python3 publisher.py --dry-run --news-id N
```

### Prod

```bash
# update both services: crawler venv, migrations, and pipeline code in one pull
sudo /opt/posinus/crawler/scripts/update-ubuntu.sh

# pipeline units and config only; the owner runs it, it creates the service user
sudo bash /opt/posinus/pipeline/deploy/install.sh

# status
sudo systemctl is-active posinus-web.service posinus-worker.service
systemctl list-timers 'posinus-*.timer'
sudo journalctl -u posinus-publisher.service -n 50
sudo systemctl start posinus-evaluator.service
sudo sqlite3 /var/lib/posinus/posinus.sqlite3 'PRAGMA integrity_check;'

# model and batch tuning: edit /etc/posinus/pipeline.env, applies on the next timer run
```

Manual pipeline batch as the service user:

```bash
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; umask 0007; \
  python3 /opt/posinus/pipeline/evaluator.py --limit 3'
```

Is the project token accepted, and does the grant cover every pinned model (no model call):

```bash
sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
  python3 /opt/posinus/pipeline/tools/router_check.py --also deepseek/deepseek-v4-pro'
```

## Host-specific quirks

### Dev

- `127.0.0.1:8000` is the crawler web UI (waitress, redirects to https); the model router is
  on `8088`. Do not confuse the two.
- The SQLite database must stay on a local, non-synchronized disk.
- `crawler/tests/test_ui.py` reads `deploy/systemd/posinus-web.service` by relative path, so
  run pytest from `crawler/`.

### Prod

- SQLite sidecar files (`-wal`, `-shm`) must stay group-accessible: clients run with
  `umask 0007`. See `docs/contracts/database-contract.md`.
- Set `POSINUS_SECURE=1` only after HTTPS termination is configured.
- `newscrawler.wildcar.org` is the live operator UI hostname with a Let's Encrypt
  certificate. It kept its old name on purpose: renaming it means DNS plus a new certificate.
- Talk to the router at `/mcp/` WITH the trailing slash (the default everywhere since
  2026-07-30). FastMCP answers `/mcp` with a 307 to `/mcp/` — and issues it without
  reading the request body, so a megabyte-scale POST (a picture in `images_b64`)
  overflows the socket buffer and dies with an instant ECONNRESET instead of the
  redirect (what looked like a 4 MB message cap and flaky resets on 2026-07-30 was
  all this). Both clients still follow 307/308 manually (urllib refuses to re-POST),
  which is enough for small bodies only. Killing the redirect inside model-router-mcp
  (rewrite `scope["path"]` in the ASGI middleware; its 401 branch answers without
  draining the body too) is still open.
- The router's deepseek adapter forwards only `temperature`, `max_tokens` and `top_p`.
  `response_format` (JSON mode) never reaches the provider, so strict JSON relies on the
  prompt plus validation.
- Stop every direct SQLite client before migrations or a database restore. Their units are
  listed in `/etc/posinus/update-services`.
- The dead NodeSource apt repo (`deb.nodesource.com` answered 403 since 2026-07-27, failing
  `apt-get update` and therefore the Playwright dependency step of `update-ubuntu.sh`) was
  removed from the host on 2026-07-27: nothing was installed from it since apt nodejs was
  purged on 2026-04-23 — node exists only via keeper's nvm. `update-ubuntu.sh` was verified
  working end-to-end the same day. Pipeline-only changes can still be shipped with
  `sudo git -C /opt/posinus pull --ff-only` while the pipeline services are inactive
  (they are oneshots and run in place; no venv, no migrations).
