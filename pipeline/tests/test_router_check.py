"""tools/router_check.py: the grant against what the pipeline pins."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import daypic
import evaluator
import preparer
import router_check

GLM = {"provider": "openrouter", "model_id": "z-ai/glm-5.3-flash", "is_active": True}
IMAGE = {"provider": "openrouter", "model_id": "openai/gpt-image-2.5-sunburst", "is_active": True}


class PinnedPairsTests(unittest.TestCase):
    def _pairs(self, cfg=None, pcfg=None, slots=()):
        return router_check.pinned_pairs(
            cfg or evaluator.Config(provider="openrouter", model_id="z-ai/glm-5.3-flash"),
            pcfg or preparer.PreparerConfig(), daypic.DaypicConfig(), list(slots))

    def test_the_decision_model_counts_only_when_it_is_called(self):
        chat = evaluator.Config(final_check=True, final_check_mode="chat")
        shadow = evaluator.Config(final_check=True, final_check_mode="shadow")
        self.assertNotIn("~typesafe/jev-latest", [model for _, _, model in self._pairs(chat)])
        self.assertIn("~typesafe/jev-latest", [model for _, _, model in self._pairs(shadow)])

    def test_a_feature_switched_off_asks_for_nothing(self):
        off = preparer.PreparerConfig(image_provider="", image_check_provider="", duplicate_check_provider="")
        self.assertEqual([purpose for purpose, _, _ in self._pairs(pcfg=off)], ["scoring and retelling"])

    def test_a_slot_falls_back_to_the_shared_settings(self):
        slot = mock.Mock(slot="day", chat_provider="", chat_model="", image_provider="", image_model="")
        pairs = self._pairs(slots=[slot])
        self.assertIn(("daypic day: prompt", "openrouter", "z-ai/glm-5.3-flash"), pairs)
        self.assertIn(("daypic day: picture", "openrouter", "openai/gpt-image-2.5-sunburst"), pairs)


class VerdictTests(unittest.TestCase):
    PROJECT = {"id": "posinus", "all_models": False, "models": [GLM, dict(IMAGE, is_active=False)]}

    def test_a_granted_pair_passes(self):
        self.assertEqual(router_check.verdict(("x", "openrouter", "z-ai/glm-5.3-flash"), self.PROJECT), "")

    def test_the_same_model_on_another_provider_is_not_granted(self):
        self.assertEqual(router_check.verdict(("x", "deepseek", "z-ai/glm-5.3-flash"), self.PROJECT),
                         "NOT GRANTED")

    def test_a_retired_model_is_named(self):
        self.assertIn("retired", router_check.verdict(
            ("x", "openrouter", "openai/gpt-image-2.5-sunburst"), self.PROJECT))

    def test_an_unpinned_request_needs_something_on_the_provider(self):
        self.assertEqual(router_check.verdict(("x", "openrouter", ""), self.PROJECT), "")
        self.assertIn("nothing granted", router_check.verdict(("x", "deepseek", ""), self.PROJECT))

    def test_a_project_holding_the_whole_registry_passes_everything(self):
        self.assertEqual(router_check.verdict(("x", "any", "thing"), {"all_models": True, "models": []}), "")


class MainTests(unittest.TestCase):
    ENV = {"ROUTER_AUTH_TOKEN": "mrp_x", "EVALUATOR_PROVIDER": "openrouter",
           "EVALUATOR_MODEL": "z-ai/glm-5.3-flash", "EVALUATOR_FINAL_CHECK_MODE": "chat",
           "IMAGE_PROVIDER": "", "IMAGE_CHECK_PROVIDER": "", "DUPLICATE_CHECK_PROVIDER": "",
           "NEWS_DB_PATH": "/nonexistent/news.sqlite3"}

    def _main(self, reply, argv=()):
        with mock.patch.dict(router_check.evaluator.os.environ, self.ENV, clear=True), \
             mock.patch.object(evaluator, "call_tool", side_effect=reply) as call, \
             mock.patch("builtins.print"):
            code = router_check.main(list(argv))
        return code, call

    def test_a_covered_grant_is_exit_zero_and_spends_no_model_call(self):
        code, call = self._main([{"id": "posinus", "name": "Posinus", "status": "active", "models": [GLM]}])
        self.assertEqual(code, 0)
        self.assertEqual(call.call_args.args[1], "get_project")

    def test_a_missing_pair_is_exit_one(self):
        project = {"id": "posinus", "name": "Posinus", "status": "active", "models": [GLM]}
        code, _ = self._main([project], ["--also", "deepseek/deepseek-v4-pro"])
        self.assertEqual(code, 1)

    def test_a_refused_token_is_exit_three(self):
        code, _ = self._main(evaluator.RouterRefused("unauthenticated"))
        self.assertEqual(code, evaluator.ROUTER_REFUSED_EXIT)


if __name__ == "__main__":
    unittest.main()
