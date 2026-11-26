"""Картина дня: the slot gate, the two-stage generation and the publish flow."""

from __future__ import annotations

import base64
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import daypic
import evaluator
import publisher
import retention

# 10:00 Moscow on 2026-07-29 — past the default slot time in most tests.
NOW = datetime(2026, 7, 29, 7, 0, tzinfo=timezone.utc)
MSK = ZoneInfo("Europe/Moscow")
DAY = "2026-07-29"

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 4000

CHAT_REPLY = {
    "text": json.dumps(
        {"prompt": "готовый промпт", "description": "Сегодня день дружбы."},
        ensure_ascii=False,
    ),
    "model_id": "chat-m",
}

SLOT_COLUMNS = (
    "slot", "enabled", "title", "generate_at", "prompt", "system_prompt", "styles",
    "chat_provider", "chat_model", "chat_reasoning_effort", "chat_web_search",
    "image_provider", "image_model", "image_size", "image_size_wide",
)

CREATE_SLOT_TABLE = (
    "CREATE TABLE exchange_daypic_slot (slot TEXT PRIMARY KEY, enabled INTEGER, "
    "title TEXT, generate_at TEXT, prompt TEXT, system_prompt TEXT, styles TEXT, "
    "chat_provider TEXT, chat_model TEXT, chat_reasoning_effort TEXT, "
    "chat_web_search INTEGER, image_provider TEXT, image_model TEXT, "
    "image_size TEXT, image_size_wide TEXT)"
)


def make_slot(**overrides) -> daypic.Slot:
    values = dict(
        slot="day", title="Картина дня", generate_at="08:00",
        prompt="Подготовь промпт для картины дня.", system_prompt="Ты готовишь промпт.",
        styles=("low-poly", "vaporwave", "surrealism"),
    )
    values.update(overrides)
    return daypic.Slot(**values)


class StyleAndGateTests(unittest.TestCase):
    def test_a_used_style_is_not_picked_again(self):
        styles = ("a", "b", "c")
        for _ in range(20):
            self.assertEqual(daypic.pick_style(styles, {"a", "c"}), "b")

    def test_all_styles_spent_means_any_style(self):
        styles = ("a", "b")
        self.assertIn(daypic.pick_style(styles, {"a", "b"}), styles)

    def test_no_styles_means_no_style(self):
        self.assertEqual(daypic.pick_style((), set()), "")

    def test_the_slot_waits_for_its_time(self):
        slot = make_slot(generate_at="08:00")
        before = datetime(2026, 7, 29, 7, 59, tzinfo=MSK)
        after = datetime(2026, 7, 29, 8, 0, tzinfo=MSK)
        self.assertFalse(daypic.slot_due(slot, before))
        self.assertTrue(daypic.slot_due(slot, after))

    def test_an_unparsable_time_fails_towards_generating(self):
        slot = make_slot(generate_at="skoro")
        self.assertTrue(daypic.slot_due(slot, datetime(2026, 7, 29, 0, 1, tzinfo=MSK)))

    def test_used_styles_cover_only_this_slot_and_month(self):
        with tempfile.TemporaryDirectory() as tmp:
            con = daypic.open_own_db(str(Path(tmp) / "own.sqlite3"))
            for day, slot, style in (
                ("2026-07-01", "day", "a"), ("2026-07-02", "day", "b"),
                ("2026-06-30", "day", "c"),        # last month
                ("2026-07-03", "evening", "d"),    # another slot
            ):
                con.execute(
                    "INSERT INTO daypic_item (day, slot, status, style) VALUES (?, ?, 'published', ?)",
                    (day, slot, style),
                )
            con.commit()
            self.assertEqual(daypic.used_styles(con, "day", DAY), {"a", "b"})
            con.close()


class PromptTests(unittest.TestCase):
    def test_the_request_carries_date_style_task_and_the_format(self):
        slot = make_slot()
        request = daypic.build_prompt_request(slot, NOW.astimezone(MSK), "surrealism")
        self.assertIn("2026-07-29", request)
        self.assertIn("среда", request)
        self.assertIn("surrealism", request)
        self.assertIn(slot.prompt, request)
        self.assertIn('"description"', request)
        self.assertIn("ориентацию", request.lower())

    def test_the_json_reply_becomes_prompt_and_description(self):
        cfg = evaluator.Config()
        with mock.patch.object(evaluator, "chat", return_value=CHAT_REPLY):
            prompt, description, model = daypic.build_prompt(
                cfg, make_slot(), NOW.astimezone(MSK), "low-poly")
        self.assertEqual(prompt, "готовый промпт")
        self.assertEqual(description, "Сегодня день дружбы.")
        self.assertEqual(model, "chat-m")

    def test_the_request_forbids_links_in_the_description(self):
        request = daypic.build_prompt_request(make_slot(), NOW.astimezone(MSK), "")
        self.assertIn("без ссылок", request)

    def test_source_links_are_stripped_from_the_description(self):
        """Prod 2026-08-11: with web search on, the model cited its sources."""
        reply = json.dumps({
            "prompt": "готовый промпт",
            "description": (
                "Сегодня Калинник — день калины и утренних туманов. "
                "Также отмечают [День белого гриба](https://calend.ru/holidays/0/0/3237/). "
                "Источники: calend.ru/day/8-11/, ortox.ru/calendar/day/2026/8/11/, "
                "tass.ru/info/5173586."
            ),
        }, ensure_ascii=False)
        _, description = daypic.parse_prompt_reply(reply)
        self.assertEqual(
            description,
            "Сегодня Калинник — день калины и утренних туманов. "
            "Также отмечают День белого гриба.")

    def test_bare_urls_and_emptied_brackets_are_cleaned(self):
        self.assertEqual(
            daypic.strip_source_links(
                "День шахтёра (https://tass.ru/info/1) и день кино (www.calend.ru/day/)."),
            "День шахтёра и день кино.")

    def test_slot_model_hints_override_the_config(self):
        cfg = evaluator.Config(provider="deepseek", model_id="deepseek-v4-pro")
        seen = {}

        def fake_chat(chat_cfg, messages):
            seen["provider"], seen["model"] = chat_cfg.provider, chat_cfg.model_id
            return CHAT_REPLY

        with mock.patch.object(evaluator, "chat", side_effect=fake_chat):
            daypic.build_prompt(cfg, make_slot(chat_provider="codex-oauth", chat_model="gpt-6"),
                                NOW.astimezone(MSK), "")
        self.assertEqual(seen, {"provider": "codex-oauth", "model": "gpt-6"})

    def test_web_search_reaches_both_the_router_and_the_words(self):
        """The tool is only half of it: the model also has to be told to use it."""
        cfg = evaluator.Config()
        seen = {}

        def fake_chat(chat_cfg, messages):
            seen["params"] = dict(chat_cfg.params)
            seen["request"] = messages[-1]["content"]
            return CHAT_REPLY

        slot = make_slot(chat_reasoning_effort="medium", chat_web_search=True)
        with mock.patch.object(evaluator, "chat", side_effect=fake_chat):
            daypic.build_prompt(cfg, slot, NOW.astimezone(MSK), "")
        self.assertEqual(seen["params"]["reasoning_effort"], "medium")
        self.assertTrue(seen["params"]["web_search"])
        self.assertIn("интернете", seen["request"])
        self.assertIn("российским", seen["request"])

    def test_reasoning_is_spelled_for_the_slot_provider(self):
        """OpenRouter reads `reasoning: {effort}`; codex-oauth reads `reasoning_effort`."""
        seen = {}

        def fake_chat(chat_cfg, messages):
            seen["params"] = dict(chat_cfg.params)
            return CHAT_REPLY

        slot = make_slot(chat_provider="openrouter", chat_model="openai/gpt-5.6-sol",
                         chat_reasoning_effort="medium", chat_web_search=True)
        with mock.patch.object(evaluator, "chat", side_effect=fake_chat):
            daypic.build_prompt(evaluator.Config(), slot, NOW.astimezone(MSK), "")
        self.assertEqual(seen["params"]["reasoning"], {"effort": "medium"})
        self.assertNotIn("reasoning_effort", seen["params"])
        self.assertTrue(seen["params"]["web_search"])

    def test_a_slot_without_search_sends_neither_param_nor_the_line(self):
        cfg = evaluator.Config()
        seen = {}

        def fake_chat(chat_cfg, messages):
            seen["params"] = dict(chat_cfg.params)
            seen["request"] = messages[-1]["content"]
            return CHAT_REPLY

        with mock.patch.object(evaluator, "chat", side_effect=fake_chat):
            daypic.build_prompt(cfg, make_slot(), NOW.astimezone(MSK), "")
        self.assertNotIn("web_search", seen["params"])
        self.assertNotIn("reasoning_effort", seen["params"])
        self.assertNotIn("интернете", seen["request"])

    def test_a_plain_text_reply_is_still_a_prompt(self):
        """The model wrote a prompt, just not the JSON envelope: use it."""
        cfg = evaluator.Config()
        with mock.patch.object(evaluator, "chat", return_value={"text": "просто промпт", "model_id": "m"}):
            prompt, description, _ = daypic.build_prompt(cfg, make_slot(), NOW.astimezone(MSK), "")
        self.assertEqual(prompt, "просто промпт")
        self.assertEqual(description, "")

    def test_two_failures_fall_back_to_the_template(self):
        cfg = evaluator.Config()
        with mock.patch.object(evaluator, "chat", side_effect=evaluator.McpError("down")):
            prompt, description, model = daypic.build_prompt(
                cfg, make_slot(), NOW.astimezone(MSK), "surrealism")
        self.assertEqual(model, "fallback-template")
        self.assertEqual(description, "")
        self.assertIn("2026-07-29", prompt)
        self.assertIn("surrealism", prompt)


class GenerateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = daypic.DaypicConfig(daypic_dir=self.tmp.name, image_provider="codex-oauth")
        self.router = evaluator.Config()

    def tearDown(self):
        self.tmp.cleanup()

    def test_both_renditions_land_under_stable_names(self):
        reply = {"image_b64": [base64.b64encode(PNG).decode()], "model_id": "gpt-image-2"}
        with mock.patch.object(evaluator, "call_tool", return_value=reply) as call:
            vertical, wide, model = daypic.generate_pictures(
                self.cfg, self.router, make_slot(), "prompt", DAY)
        self.assertEqual(Path(vertical).name, f"{DAY}-day.png")
        self.assertEqual(Path(wide).name, f"{DAY}-day-wide.png")
        self.assertEqual(model, "gpt-image-2")
        sizes = [call_args.args[2]["params"]["size"] for call_args in call.call_args_list]
        self.assertEqual(sizes, ["1024x1536", "1536x1024"])

    def test_openrouter_gets_the_frame_as_an_aspect_ratio_and_jpeg(self):
        """The images endpoint reads `aspect_ratio`, not `size`; JPEG keeps the
        inline base64 reply under the MCP message cap."""
        cfg = daypic.DaypicConfig(daypic_dir=self.tmp.name)  # the defaults: OpenRouter
        self.assertEqual((cfg.image_provider, cfg.image_model),
                         ("openrouter", "openai/gpt-image-2.5-sunburst"))
        jpeg = (b"\xff\xd8\xff\xc0" + (17).to_bytes(2, "big") + b"\x08"
                + (1536).to_bytes(2, "big") + (1024).to_bytes(2, "big") + b"x" * 4000)
        reply = {"image_b64": [base64.b64encode(jpeg).decode()], "model_id": "openai/gpt-image-2.5-sunburst"}
        with mock.patch.object(evaluator, "call_tool", return_value=reply) as call:
            vertical, wide, model = daypic.generate_pictures(cfg, self.router, make_slot(), "prompt", DAY)
        params = [args.args[2]["params"] for args in call.call_args_list]
        self.assertEqual(params, [{"aspect_ratio": "2:3", "output_format": "jpeg"},
                                  {"aspect_ratio": "3:2", "output_format": "jpeg"}])
        self.assertEqual([args.args[2]["model_id"] for args in call.call_args_list],
                         ["openai/gpt-image-2.5-sunburst"] * 2)
        self.assertEqual(Path(vertical).name, f"{DAY}-day.jpg")
        self.assertEqual(Path(wide).name, f"{DAY}-day-wide.jpg")

    def test_a_jpeg_frame_is_measured_too(self):
        """A landscape JPEG where a portrait was asked for is logged like a PNG."""
        landscape = (b"\xff\xd8\xff\xe0" + (16).to_bytes(2, "big") + b"JFIF" + b"\x00" * 10
                     + b"\xff\xc2" + (17).to_bytes(2, "big") + b"\x08"
                     + (1024).to_bytes(2, "big") + (1536).to_bytes(2, "big") + b"x" * 4000)
        self.assertEqual(daypic._image_size(landscape), (1536, 1024))
        self.assertIsNone(daypic._image_size(b"RIFF" + b"\x00" * 40))
        cfg = daypic.DaypicConfig(daypic_dir=self.tmp.name)
        reply = {"image_b64": [base64.b64encode(landscape).decode()], "model_id": "m"}
        with mock.patch.object(evaluator, "call_tool", return_value=reply):
            with self.assertLogs("posinus-daypic", level="WARNING") as logs:
                daypic.generate_picture(cfg, self.router, make_slot(), "prompt", DAY,
                                        "1024x1536", "vertical")
        self.assertIn("asked for a vertical frame, got 1536x1024", "\n".join(logs.output))

    def test_the_orientation_travels_in_the_prompt_too(self):
        """codex-oauth drops params.size, so the frame has to be said in words."""
        reply = {"image_b64": [base64.b64encode(PNG).decode()], "model_id": "m"}
        with mock.patch.object(evaluator, "call_tool", return_value=reply) as call:
            daypic.generate_pictures(self.cfg, self.router, make_slot(), "сцена", DAY)
        prompts = [args.args[2]["prompt"] for args in call.call_args_list]
        self.assertTrue(prompts[0].startswith(daypic.ORIENTATIONS["vertical"]))
        self.assertTrue(prompts[1].startswith(daypic.ORIENTATIONS["horizontal"]))
        self.assertIn("сцена", prompts[0])

    def test_a_frame_that_comes_back_the_wrong_way_is_logged(self):
        landscape = (b"\x89PNG\r\n\x1a\n" + b"\x00" * 4 + b"IHDR"
                     + (1536).to_bytes(4, "big") + (1024).to_bytes(4, "big") + b"x" * 4000)
        reply = {"image_b64": [base64.b64encode(landscape).decode()], "model_id": "m"}
        with mock.patch.object(evaluator, "call_tool", return_value=reply):
            with self.assertLogs("posinus-daypic", level="WARNING") as logs:
                daypic.generate_picture(self.cfg, self.router, make_slot(), "prompt", DAY,
                                        "1024x1536", "vertical")
        self.assertIn("asked for a vertical frame, got 1536x1024", "\n".join(logs.output))

    def test_a_failed_horizontal_does_not_hold_the_day(self):
        reply = {"image_b64": [base64.b64encode(PNG).decode()], "model_id": "m"}
        calls = []

        def fake_call(url, tool, arguments, token=None):
            calls.append(arguments)
            if arguments["params"]["size"] == "1536x1024":
                raise evaluator.McpError("no wide today")
            return reply

        with mock.patch.object(evaluator, "call_tool", side_effect=fake_call):
            vertical, wide, _ = daypic.generate_pictures(
                self.cfg, self.router, make_slot(), "prompt", DAY)
        self.assertTrue(Path(vertical).exists())
        self.assertIsNone(wide)
        self.assertNotIn("app_url", calls[0])

    def test_a_refusal_retries_once_with_the_safe_suffix(self):
        reply = {"image_b64": [base64.b64encode(PNG).decode()], "model_id": "m"}
        calls = []

        def fake_call(url, tool, arguments, token=None):
            calls.append(arguments["prompt"])
            if len(calls) == 1:
                raise evaluator.McpError("safety refusal")
            return reply

        with mock.patch.object(evaluator, "call_tool", side_effect=fake_call):
            daypic.generate_picture(self.cfg, self.router, make_slot(), "prompt", DAY,
                                    "1024x1536", "vertical")
        self.assertEqual(len(calls), 2)
        self.assertIn(daypic.SAFE_SUFFIX, calls[1])

    def test_two_refusals_fail_the_day(self):
        with mock.patch.object(evaluator, "call_tool", side_effect=evaluator.McpError("no")):
            with self.assertRaises(daypic.DaypicError):
                daypic.generate_picture(self.cfg, self.router, make_slot(), "prompt", DAY,
                                    "1024x1536", "vertical")

    def test_an_implausibly_small_image_is_rejected(self):
        reply = {"image_b64": [base64.b64encode(b"tiny").decode()]}
        with mock.patch.object(evaluator, "call_tool", return_value=reply):
            with self.assertRaises(daypic.DaypicError):
                daypic.generate_picture(self.cfg, self.router, make_slot(), "prompt", DAY,
                                    "1024x1536", "vertical")


class SlotLoadingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.news_db = str(Path(self.tmp.name) / "news.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def _create_table(self, rows=()):
        con = sqlite3.connect(self.news_db)
        con.execute(CREATE_SLOT_TABLE)
        con.executemany(
            f"INSERT INTO exchange_daypic_slot ({', '.join(SLOT_COLUMNS)}) "
            f"VALUES ({', '.join('?' * len(SLOT_COLUMNS))})", rows,
        )
        con.commit()
        con.close()

    def test_a_database_without_the_table_means_no_slots(self):
        sqlite3.connect(self.news_db).close()
        self.assertEqual(daypic.load_slots(self.news_db), [])

    def test_only_enabled_slots_are_loaded(self):
        self._create_table([
            ("day", 1, "Картина дня", "08:00", "задание", "система", "a\nb\n",
             "codex-oauth", "gpt-5.5", "medium", 1, "", "", "", "1600x900"),
            ("evening", 0, "Картина вечера", "20:00", "з", "с", "",
             "", "", "", 0, "", "", "", ""),
        ])
        slots = daypic.load_slots(self.news_db)
        self.assertEqual([slot.slot for slot in slots], ["day"])
        self.assertEqual(slots[0].styles, ("a", "b"))
        self.assertEqual(slots[0].image_size_wide, "1600x900")
        self.assertEqual(slots[0].chat_reasoning_effort, "medium")
        self.assertTrue(slots[0].chat_web_search)


class WildcarOrgTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.own_db = str(root / "own.sqlite3")
        self.requests = root / "requests"
        self.requests.mkdir()
        self.content = root / "content"
        self.cfg = daypic.DaypicConfig(own_db=self.own_db, wildcar_section="kartina")
        self.pub_cfg = publisher.PublisherConfig(
            wildcar_base="https://wildcar.org", wildcar_content_dir=str(self.content),
            requests_dir=str(self.requests), wildcar_wait_seconds=1,
        )
        self.picture = root / "2026-07-29-day-wide.png"
        self.picture.write_bytes(PNG)

    def tearDown(self):
        self.tmp.cleanup()

    def _row(self, con):
        con.execute(
            "INSERT INTO daypic_item (day, slot, status, title, caption, file_path) "
            "VALUES (?, 'day', 'generated', 'Картина дня · 29 июля 2026', 'Сегодня праздник.', ?)",
            (DAY, str(self.picture)),
        )
        con.commit()
        return con.execute("SELECT * FROM daypic_item").fetchone()

    def test_the_issue_page_index_and_marker_are_written(self):
        con = daypic.open_own_db(self.own_db)
        row = self._row(con)
        item = publisher.PreparedNews(
            news_id=row["id"], title=row["title"], paragraphs=[row["caption"]],
            lead_image=str(self.picture), source_url="", source_name="",
            images=[(str(self.picture), "")],
        )
        with mock.patch.object(publisher, "http_send", return_value=(200, b"")):
            url = daypic.publish_wildcar_org(self.cfg, self.pub_cfg, con, row, item)
        con.close()

        self.assertEqual(url, "https://wildcar.org/kartina/2026-07-29/")
        page = (self.content / "kartina" / "2026-07-29" / "index.md").read_text(encoding="utf-8")
        # the publication time first (the site's home feed sorts by it), then the tags
        self.assertRegex(page, r'\A---\ndate: 20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00\ntags:\n  - "картина дня"\n---\n')
        self.assertIn("# Картина дня · 29 июля 2026", page)
        self.assertIn("![](2026-07-29-day-wide.png)", page)
        self.assertIn("Сегодня праздник.", page)
        self.assertTrue((self.content / "kartina" / "2026-07-29" / "2026-07-29-day-wide.png").exists())
        index = (self.content / "kartina" / "index.md").read_text(encoding="utf-8")
        self.assertIn("[Картина дня · 29 июля 2026](2026-07-29/index.md)", index)
        self.assertTrue((self.requests / publisher.WILDCAR_REBUILD_MARKER).exists())

    def test_a_page_that_never_comes_live_raises(self):
        con = daypic.open_own_db(self.own_db)
        row = self._row(con)
        item = publisher.PreparedNews(
            news_id=row["id"], title=row["title"], paragraphs=[],
            lead_image=str(self.picture), source_url="", source_name="",
            images=[(str(self.picture), "")],
        )
        with mock.patch.object(publisher, "http_send", return_value=(404, b"")):
            with self.assertRaises(publisher.PublishError):
                daypic.publish_wildcar_org(self.cfg, self.pub_cfg, con, row, item)
        con.close()


class RunTests(unittest.TestCase):
    """The whole pass over a real (temporary) pair of databases; only the
    router and the platform adapters are faked."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.news_db = str(root / "news.sqlite3")
        self.own_db = str(root / "own.sqlite3")
        self.requests = root / "requests"
        self.requests.mkdir()
        con = sqlite3.connect(self.news_db)
        con.execute(CREATE_SLOT_TABLE)
        con.execute(
            "INSERT INTO exchange_daypic_slot VALUES "
            "('day', 1, 'Картина дня', '08:00', 'задание', 'система', 'low-poly', "
            "'', '', '', 0, '', '', '', '')"
        )
        con.commit()
        con.close()
        daypic.open_own_db(self.own_db).close()
        self.cfg = daypic.DaypicConfig(
            news_db=self.news_db, own_db=self.own_db,
            daypic_dir=str(root / "daypic"),
        )
        self.router = evaluator.Config(router_token="t")
        self.pub_cfg = publisher.PublisherConfig(
            own_db=self.own_db, tg_token="tg-token", requests_dir=str(self.requests),
            max_attempts=2,
        )

    def tearDown(self):
        self.tmp.cleanup()

    def _rows(self, sql, params=()):
        con = sqlite3.connect(self.own_db)
        con.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in con.execute(sql, params)]
        finally:
            con.close()

    def _run(self, adapters=None, dry_run=False, ignore_time=False, now=NOW, issue_day=None):
        counters = {}
        reply = {"image_b64": [base64.b64encode(PNG).decode()], "model_id": "gpt-image-2"}
        patches = [
            mock.patch.object(publisher.PublisherConfig, "from_env", return_value=self.pub_cfg),
            mock.patch.object(evaluator, "chat", return_value=dict(CHAT_REPLY)),
            mock.patch.object(evaluator, "call_tool", return_value=reply),
            mock.patch.dict(publisher.ADAPTERS, adapters or
                            {"telegram": mock.Mock(return_value="https://t.me/posinus/1")}),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        code = daypic.run(self.cfg, self.router, dry_run=dry_run,
                          ignore_time=ignore_time, counters=counters, now=now,
                          issue_day=issue_day)
        return code, counters

    def test_a_router_refusal_costs_the_day_no_attempt(self):
        counters: dict = {}
        refusal = evaluator.RouterRefused("unauthenticated")
        with mock.patch.object(publisher.PublisherConfig, "from_env", return_value=self.pub_cfg), \
             mock.patch.object(evaluator, "chat", side_effect=refusal), \
             mock.patch.object(evaluator, "call_tool") as image_call:
            with self.assertRaises(evaluator.RouterRefused):
                daypic.run(self.cfg, self.router, dry_run=False, counters=counters, now=NOW)
        image_call.assert_not_called()   # no built-in template after a refusal
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])
        self.assertEqual(counters["router_refused"], "unauthenticated")

    def test_a_refused_picture_call_costs_the_day_no_attempt(self):
        refusal = evaluator.RouterRefused("model_not_allowed")
        with mock.patch.object(publisher.PublisherConfig, "from_env", return_value=self.pub_cfg), \
             mock.patch.object(evaluator, "chat", return_value=dict(CHAT_REPLY)), \
             mock.patch.object(evaluator, "call_tool", side_effect=refusal):
            with self.assertRaises(evaluator.RouterRefused):
                daypic.run(self.cfg, self.router, dry_run=False, counters={}, now=NOW)
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])

    def test_a_given_up_day_can_be_redrawn_by_hand(self):
        """2026-09-05/06: four burnt attempts each, the router fixed a day later."""
        self.cfg.max_attempts = 2
        con = daypic.open_own_db(self.own_db)
        con.execute("INSERT INTO daypic_item (day, slot, status, title, attempts, error) "
                    "VALUES ('2026-07-01', 'day', 'error', 'Картина дня', 2, 'HTTP 400')")
        con.commit()
        con.close()

        code, counters = self._run(now=NOW.replace(hour=3), issue_day=date(2026, 7, 1))

        self.assertEqual(code, 0)
        self.assertEqual(counters["generated"], 1)
        item = self._rows("SELECT * FROM daypic_item WHERE day = '2026-07-01'")[0]
        self.assertEqual(item["status"], "published")
        self.assertEqual(item["title"], "Картина дня · 1 июля 2026")
        self.assertTrue(item["file_path"].endswith("2026-07-01-day.png"))
        request = evaluator.chat.call_args.kwargs.get("messages") or evaluator.chat.call_args.args
        self.assertIn("2026-07-01", str(request))
        self.assertEqual(len(self._rows("SELECT * FROM daypic_item")), 1)  # no row for «today»

    def test_a_manual_day_already_published_is_left_alone(self):
        self._run()
        code, counters = self._run(issue_day=NOW.astimezone(daypic._zone(self.cfg.tz)).date())
        self.assertEqual(code, 0)
        self.assertEqual(counters["generated"], 0)

    def test_the_cli_rejects_a_malformed_day(self):
        with self.assertRaises(SystemExit):
            daypic.main(["--day", "вчера", "--dry-run"])

    def test_a_due_slot_generates_both_pictures_and_publishes(self):
        telegram = mock.Mock(return_value="https://t.me/posinus/1")
        code, counters = self._run(adapters={"telegram": telegram})
        self.assertEqual(code, 0)
        self.assertEqual(counters["generated"], 1)
        self.assertEqual(counters["published"], 1)
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["status"], "published")
        self.assertEqual(items[0]["day"], DAY)
        self.assertEqual(items[0]["style"], "low-poly")
        self.assertEqual(items[0]["title"], "Картина дня · 29 июля 2026")
        self.assertEqual(items[0]["caption"], "Сегодня день дружбы.")
        self.assertTrue(Path(items[0]["file_path"]).name.endswith("-day.png"))
        self.assertTrue(Path(items[0]["file_path_wide"]).name.endswith("-day-wide.png"))
        # Telegram got the vertical picture and the caption text.
        sent = telegram.call_args.args[1]
        self.assertEqual(sent.lead_image, items[0]["file_path"])
        self.assertEqual(sent.paragraphs, ["Сегодня день дружбы."])
        pubs = self._rows("SELECT * FROM daypic_publication")
        self.assertEqual([(p["platform"], p["status"]) for p in pubs], [("telegram", "ok")])

    def test_non_telegram_platforms_take_the_horizontal_picture(self):
        vk = mock.Mock(return_value="https://vk.ru/wall-1_2")
        self.pub_cfg.vk_token, self.pub_cfg.vk_group_id = "vk-token", "1"
        self._run(adapters={"telegram": mock.Mock(return_value="u"), "vk": vk})
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(vk.call_args.args[1].lead_image, items[0]["file_path_wide"])

    def test_vk_gets_the_wildcar_ru_page_for_its_link_card(self):
        # site runs before vk inside one loop, and vk's link mode links the
        # page site has just made (Эгея gives it an og:image, VK a card)
        site = mock.Mock(return_value="https://wildcar.ru/all/kartina/")
        vk = mock.Mock(return_value="https://vk.ru/wall-1_2")
        self.pub_cfg.site_password = "pw"
        self.pub_cfg.vk_token, self.pub_cfg.vk_group_id = "vk-token", "1"
        self._run(adapters={"telegram": mock.Mock(return_value="u"), "site": site, "vk": vk})
        self.assertEqual(vk.call_args.args[1].page_url, "https://wildcar.ru/all/kartina/")

    def test_the_vk_story_takes_the_vertical_picture_and_links_the_site_page(self):
        site = mock.Mock(return_value="https://wildcar.ru/all/kartina/")
        vk = mock.Mock(return_value="https://vk.ru/wall-1_2")
        story = mock.Mock(return_value="https://vk.com/story-1_3")
        self.pub_cfg.site_password = "pw"
        self.pub_cfg.vk_token, self.pub_cfg.vk_group_id = "vk-token", "1"
        self._run(adapters={"telegram": mock.Mock(return_value="u"), "site": site, "vk": vk, "vk_story": story})
        items = self._rows("SELECT * FROM daypic_item")
        sent = story.call_args.args[1]
        self.assertEqual(sent.lead_image, items[0]["file_path"])            # vertical
        self.assertEqual(sent.page_url, "https://wildcar.ru/all/kartina/")  # the button
        # the wall post: wildcar.org is off here, so no direct picture link either
        self.assertEqual(vk.call_args.args[1].image_urls, [])
        pubs = {p["platform"]: p for p in self._rows("SELECT * FROM daypic_publication")}
        self.assertEqual(pubs["vk_story"]["status"], "ok")
        self.assertEqual(pubs["vk_story"]["url"], "https://vk.com/story-1_3")
        self.assertEqual(items[0]["status"], "published")

    def test_the_vk_wall_post_opens_with_the_wildcar_org_picture_link(self):
        vk = mock.Mock(return_value="https://vk.ru/wall-1_2")
        self.pub_cfg.wildcar_base = "https://wildcar.org"
        self.pub_cfg.vk_token, self.pub_cfg.vk_group_id = "vk-token", "1"
        with mock.patch.object(daypic, "publish_wildcar_org", return_value="https://wildcar.org/kartina/2026-07-29/"):
            self._run(adapters={"telegram": mock.Mock(return_value="u"), "vk": vk, "vk_story": mock.Mock(return_value="s")})
        items = self._rows("SELECT * FROM daypic_item")
        wide = Path(items[0]["file_path_wide"]).name
        self.assertEqual(vk.call_args.args[1].image_urls, [f"https://wildcar.org/kartina/2026-07-29/{wide}"])

    def test_the_vk_story_follows_vk_and_can_be_switched_off(self):
        story = mock.Mock(return_value="https://vk.com/story-1_3")
        # no VK at all: no story either
        self._run(adapters={"telegram": mock.Mock(return_value="u"), "vk_story": story})
        story.assert_not_called()
        self.assertEqual(daypic.DaypicConfig.from_env({"DAYPIC_VK_STORY": "0"}).vk_story, False)
        self.assertEqual(daypic.DaypicConfig.from_env({}).vk_story, True)

    def test_the_second_run_of_the_day_does_nothing(self):
        self._run()
        code, counters = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(counters["generated"], 0)
        self.assertEqual(len(self._rows("SELECT * FROM daypic_item")), 1)

    def test_before_generate_at_nothing_happens(self):
        early = datetime(2026, 7, 29, 3, 0, tzinfo=timezone.utc)  # 06:00 Moscow
        code, counters = self._run(now=early)
        self.assertEqual(counters["not_due"], 1)
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])

    def test_the_run_request_lifts_the_time_gate(self):
        """«Прогнать сейчас» means now, not at the slot's hour."""
        (self.requests / "run-daypic").touch()
        early = datetime(2026, 7, 29, 3, 0, tzinfo=timezone.utc)  # 06:00 Moscow
        code, counters = self._run(now=early)
        self.assertEqual(counters["generated"], 1)
        self.assertFalse((self.requests / "run-daypic").exists())

    def test_a_pause_still_consumes_the_run_request(self):
        """Otherwise the .path unit would loop the service until the pause lifts."""
        (self.requests / "run-daypic").touch()
        (self.requests / "pause").write_text("reason=проверка\n", encoding="utf-8")
        code, counters = self._run()
        self.assertTrue(counters.get("paused"))
        self.assertFalse((self.requests / "run-daypic").exists())
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])

    def test_a_dry_run_leaves_no_row_and_spends_no_image_call(self):
        with mock.patch.object(daypic, "generate_pictures") as generate:
            code, _ = self._run(dry_run=True)
        generate.assert_not_called()
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])

    def test_a_failed_generation_is_recorded_and_retried(self):
        with mock.patch.object(daypic, "generate_pictures",
                               side_effect=daypic.DaypicError("отказ")):
            code, counters = self._run()
        self.assertEqual(code, 1)
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["status"], "error")
        self.assertEqual(items[0]["attempts"], 1)
        # The next run succeeds and reuses the same row.
        code, counters = self._run()
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["status"], "published")
        self.assertEqual(items[0]["attempts"], 2)

    def test_the_day_is_given_up_after_max_attempts(self):
        self.cfg.max_attempts = 2
        with mock.patch.object(daypic, "generate_pictures",
                               side_effect=daypic.DaypicError("отказ")):
            self._run()
            self._run()
            code, counters = self._run()
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["attempts"], 2)
        self.assertEqual(counters["failed"], 0)  # the third run did not even try

    def test_a_new_day_avoids_the_styles_this_month_spent(self):
        con = daypic.open_own_db(self.own_db)
        con.execute(
            "INSERT INTO daypic_item (day, slot, status, style) VALUES ('2026-07-28', 'day', 'published', 'low-poly')")
        con.commit()
        con.close()
        news = sqlite3.connect(self.news_db)
        news.execute("UPDATE exchange_daypic_slot SET styles = 'low-poly\nvaporwave'")
        news.commit()
        news.close()
        self._run()
        items = self._rows("SELECT * FROM daypic_item WHERE day = ?", (DAY,))
        self.assertEqual(items[0]["style"], "vaporwave")

    def test_a_failing_platform_retries_and_finalizes_best_effort(self):
        boom = mock.Mock(side_effect=publisher.PublishError("vk down"))
        adapters = {"telegram": mock.Mock(return_value="url"), "vk": boom}
        self.pub_cfg.vk_token, self.pub_cfg.vk_group_id = "vk-token", "1"
        self._run(adapters=adapters)
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["status"], "generated")  # vk still pending
        code, counters = self._run(adapters=adapters)      # second failure: max_attempts=2
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["status"], "published")
        pubs = {p["platform"]: p for p in self._rows("SELECT * FROM daypic_publication")}
        self.assertEqual(pubs["telegram"]["status"], "ok")
        self.assertEqual(pubs["telegram"]["attempts"], 1)  # never re-sent
        self.assertEqual(pubs["vk"]["status"], "error")
        self.assertEqual(pubs["vk"]["attempts"], 2)

    def test_the_stop_cock_holds_the_whole_run(self):
        (self.requests / "pause").write_text("reason=проверка\n", encoding="utf-8")
        code, counters = self._run()
        self.assertTrue(counters.get("paused"))
        self.assertEqual(self._rows("SELECT * FROM daypic_item"), [])

    def test_no_platforms_saves_the_picture_and_keeps_it_generated(self):
        self.pub_cfg.tg_token = ""
        code, counters = self._run()
        items = self._rows("SELECT * FROM daypic_item")
        self.assertEqual(items[0]["status"], "generated")
        self.assertTrue(Path(items[0]["file_path"]).exists())

    def test_the_pickup_manifest_names_the_finished_files_and_the_caption(self):
        self._run()
        item = self._rows("SELECT * FROM daypic_item")[0]
        path = Path(self.cfg.daypic_dir) / f"{DAY}-day.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["day"], DAY)
        self.assertEqual(manifest["slot"], "day")
        self.assertEqual(manifest["title"], "Картина дня · 29 июля 2026")
        self.assertEqual(manifest["caption"], "Сегодня день дружбы.")
        self.assertEqual(manifest["image_model"], "gpt-image-2")
        # Bare file names, and both point at files that are on disk by now.
        self.assertEqual(manifest["vertical"], Path(item["file_path"]).name)
        self.assertEqual(manifest["wide"], Path(item["file_path_wide"]).name)
        self.assertNotIn("/", manifest["vertical"])
        self.assertTrue((path.parent / manifest["vertical"]).exists())
        self.assertTrue((path.parent / manifest["wide"]).exists())

    def test_the_manifest_is_written_even_when_every_platform_is_off(self):
        # The outside consumer picks up by the clock; our publishing is not its gate.
        self.pub_cfg.tg_token = ""
        self._run()
        self.assertTrue((Path(self.cfg.daypic_dir) / f"{DAY}-day.json").exists())

    def test_a_failed_generation_leaves_no_manifest(self):
        with mock.patch.object(daypic, "generate_pictures",
                               side_effect=daypic.DaypicError("провал")):
            self._run()
        self.assertFalse((Path(self.cfg.daypic_dir) / f"{DAY}-day.json").exists())

    def test_a_dry_run_leaves_no_manifest(self):
        self._run(dry_run=True)
        self.assertFalse((Path(self.cfg.daypic_dir) / f"{DAY}-day.json").exists())

    def test_an_unwritable_manifest_does_not_lose_the_issue(self):
        with mock.patch.object(daypic.Path, "write_text", side_effect=OSError("disk")):
            code, counters = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(counters["published"], 1)
        self.assertFalse((Path(self.cfg.daypic_dir) / f"{DAY}-day.json").exists())


class MigrateTests(unittest.TestCase):
    def test_a_first_deploy_schema_gains_the_new_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "own.sqlite3")
            con = sqlite3.connect(path)
            con.execute(
                "CREATE TABLE daypic_item (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, "
                "slot TEXT, status TEXT, title TEXT, style TEXT, prompt TEXT, file_path TEXT, "
                "prompt_model_id TEXT, image_model_id TEXT, attempts INTEGER DEFAULT 0, "
                "error TEXT, generated_at TEXT, published_at TEXT, file_purged_at TEXT, "
                "UNIQUE (day, slot))"
            )
            con.execute("INSERT INTO daypic_item (day, slot, status) VALUES ('2026-07-28', 'day', 'published')")
            con.commit()
            con.close()

            con = daypic.open_own_db(path)
            columns = {row["name"] for row in con.execute("PRAGMA table_info(daypic_item)")}
            con.close()
        self.assertIn("file_path_wide", columns)
        self.assertIn("caption", columns)


class DaypicRetentionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.own_db = str(Path(self.tmp.name) / "own.sqlite3")
        self.pictures = Path(self.tmp.name) / "daypic"
        self.pictures.mkdir()
        daypic.open_own_db(self.own_db).close()
        self.cfg = retention.RetentionConfig(own_db=self.own_db, media_dir=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _item(self, day: str) -> tuple[Path, Path]:
        vertical = self.pictures / f"{day}-day.png"
        wide = self.pictures / f"{day}-day-wide.png"
        vertical.write_bytes(b"x" * 1024)
        wide.write_bytes(b"x" * 1024)
        con = daypic.open_own_db(self.own_db)
        con.execute(
            "INSERT INTO daypic_item (day, slot, status, file_path, file_path_wide) "
            "VALUES (?, 'day', 'published', ?, ?)",
            (day, str(vertical), str(wide)),
        )
        con.commit()
        con.close()
        return vertical, wide

    def test_old_pictures_go_both_renditions_and_their_rows_stay(self):
        now = datetime(2026, 7, 29, tzinfo=timezone.utc)
        old_vertical, old_wide = self._item((now - timedelta(days=120)).date().isoformat())
        fresh_vertical, _ = self._item((now - timedelta(days=5)).date().isoformat())
        con = daypic.open_own_db(self.own_db)
        removed, _ = retention.purge_daypic(con, self.cfg, now, dry_run=False)
        con.close()
        self.assertEqual(removed, 2)
        self.assertFalse(old_vertical.exists())
        self.assertFalse(old_wide.exists())
        self.assertTrue(fresh_vertical.exists())
        rows = {row[0]: row[1] for row in sqlite3.connect(self.own_db).execute(
            "SELECT day, file_purged_at FROM daypic_item")}
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[old_vertical.name[:10]])

    def test_the_pickup_manifest_ages_with_its_pictures(self):
        now = datetime(2026, 7, 29, tzinfo=timezone.utc)
        old_day = (now - timedelta(days=120)).date().isoformat()
        self._item(old_day)
        manifest = self.pictures / f"{old_day}-day.json"
        manifest.write_text("{}", encoding="utf-8")
        con = daypic.open_own_db(self.own_db)
        removed, _ = retention.purge_daypic(con, self.cfg, now, dry_run=False)
        con.close()
        self.assertEqual(removed, 3)
        self.assertFalse(manifest.exists())

    def test_a_database_without_daypic_tables_is_fine(self):
        bare = str(Path(self.tmp.name) / "bare.sqlite3")
        con = sqlite3.connect(bare)
        removed, freed = retention.purge_daypic(
            con, self.cfg, datetime.now(timezone.utc), dry_run=False)
        con.close()
        self.assertEqual((removed, freed), (0, 0))


if __name__ == "__main__":
    unittest.main()
