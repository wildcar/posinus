#!/usr/bin/env python3
"""Does the router know this project, and does its grant cover what we pin?

Since 2026-11-26 model-router-mcp takes a project token and serves only the
(provider, model) pairs granted to that project; a pair outside the grant
answers `model_not_allowed` and stops the run that asked for it. The grant is
filled by the router's operator, the pins live here (pipeline.env and the
«Картина дня» slots in the crawler database), and nothing keeps the two in
step. This asks the router's `get_project` and compares.

Run it with the service's own environment, after a token change and before
pinning a new model:

    sudo -u posinus-pipeline bash -c 'set -a; . /etc/posinus/pipeline.env; set +a; \
        python3 /opt/posinus/pipeline/tools/router_check.py --also deepseek/deepseek-v4-pro'

`--also provider/model` adds a pair this script cannot see: the crawler's
translation model lives in crawler.env (`POSINUS_TRANSLATION_PROVIDER` /
`POSINUS_TRANSLATION_MODEL`), on the other side of the service boundary.

Spends nothing: `get_project` is not a model call. Never prints the token.
Exit code 0 when every pair is granted, 1 when one is missing, 3 when the
router refuses the token itself. Stdlib only, like the rest of the pipeline.
"""
from __future__ import annotations

import argparse
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import daypic  # noqa: E402
import evaluator  # noqa: E402
import preparer  # noqa: E402

Pair = tuple[str, str, str]   # what it is for, provider, model id


def pinned_pairs(
    cfg: "evaluator.Config", pcfg: "preparer.PreparerConfig",
    dcfg: "daypic.DaypicConfig", slots: list,
) -> list[Pair]:
    """Every (provider, model) the pipeline asks the router for, with its purpose.

    A feature switched off by an empty provider asks for nothing and is left
    out. An empty model with a provider is kept: the router then picks inside
    the grant, and the grant must hold something on that provider.
    """
    pairs: list[Pair] = [("scoring and retelling", cfg.provider, cfg.model_id)]
    if cfg.final_check and cfg.final_check_mode != "chat":
        pairs.append((f"final check ({cfg.final_check_mode})", cfg.decide_provider, cfg.decide_model))
    if pcfg.image_provider:
        pairs.append(("news illustration", pcfg.image_provider, pcfg.image_model))
    if pcfg.image_check_provider:
        pairs.append(("picture check", pcfg.image_check_provider, pcfg.image_check_model))
    if pcfg.duplicate_check_provider:
        pairs.append(("repeat check", pcfg.duplicate_check_provider, pcfg.duplicate_check_model))
    for slot in slots:
        pairs.append((f"daypic {slot.slot}: prompt",
                      slot.chat_provider or cfg.provider, slot.chat_model or cfg.model_id))
        pairs.append((f"daypic {slot.slot}: picture",
                      slot.image_provider or dcfg.image_provider, slot.image_model or dcfg.image_model))
    return pairs


def verdict(pair: Pair, project: dict) -> str:
    """'' when the grant covers the pair, otherwise what is wrong with it."""
    _, provider, model = pair
    if project.get("all_models"):
        return ""
    granted = [m for m in project.get("models") or [] if isinstance(m, dict)]
    if not model:
        on_provider = [m for m in granted if not provider or m.get("provider") == provider]
        return "" if on_provider else "nothing granted on this provider"
    for entry in granted:
        if entry.get("model_id") == model and (not provider or entry.get("provider") == provider):
            if entry.get("is_active") is False:
                return "granted, but the provider has retired the model"
            if entry.get("is_active") is None:
                return "granted, but the registry row is gone"
            return ""
    return "NOT GRANTED"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare the router project's grant with the pinned models.")
    parser.add_argument("--also", action="append", default=[], metavar="PROVIDER/MODEL",
                        help="one more pair to check (the crawler's translation model); repeatable")
    args = parser.parse_args(argv)

    cfg = evaluator.Config.from_env()
    if not cfg.router_token:
        print("ROUTER_AUTH_TOKEN is not set", file=sys.stderr)
        return 2
    try:
        project = evaluator.call_tool(cfg.router_url, "get_project", {}, token=cfg.router_token)
    except evaluator.RouterRefused as exc:
        print(exc, file=sys.stderr)
        return evaluator.ROUTER_REFUSED_EXIT
    except (evaluator.McpError, urllib.error.URLError, OSError) as exc:
        print(f"the router did not answer get_project: {exc}", file=sys.stderr)
        return 2
    if not isinstance(project, dict):
        print(f"unexpected get_project reply: {project!r}", file=sys.stderr)
        return 2

    granted = project.get("models") or []
    print(f"project {project.get('id')} «{project.get('name')}», status {project.get('status')}, "
          f"expires {project.get('expires_at') or 'never'}, "
          f"{'all models' if project.get('all_models') else f'{len(granted)} granted'}")

    dcfg = daypic.DaypicConfig.from_env()
    # load_slots answers [] for a database it cannot read, with a warning.
    pairs = pinned_pairs(cfg, preparer.PreparerConfig.from_env(), dcfg, daypic.load_slots(dcfg.news_db))
    for extra in args.also:
        provider, _, model = extra.partition("/")
        pairs.append(("--also", provider, model))

    missing = 0
    for pair in pairs:
        problem = verdict(pair, project)
        missing += bool(problem)
        purpose, provider, model = pair
        print(f"  {'!!' if problem else 'ok'}  {provider or '(any provider)'} / "
              f"{model or '(router picks)'}  [{purpose}]{'  ' + problem if problem else ''}")
    if missing:
        print(f"{missing} pair(s) the grant does not cover: ask the router's operator to add them "
              "(console, «Проекты»), or pin a granted model.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
