import contextlib
import io
import unittest
from unittest import mock

from bddlib import enforcement, state, statecmd, store
from bddlib.errors import UsageError

from tests.helpers import ProjectCase


class CreateTest(ProjectCase):
    def test_slug(self):
        for title, expected in [("Order discounts", "order-discounts"), ("  A--b  ", "a-b"), ("訂單折扣", "feature"),
                                ("Café déjà vu", "cafe-deja-vu"), ("x" * 100, "x" * 40), ("!!!", "feature")]:
            with self.subTest(title=title):
                self.assertEqual(state.slug(title), expected)

    def test_new_feature_has_a_complete_initial_state(self):
        self.assertEqual(self.feature_dir.name, "FEAT-007-order-discounts")
        data = state.load(self.feature_dir)
        self.assertEqual((data["schema"], data["feature"], data["title"], data["phase"]),
                         (1, "FEAT-007", "Order discounts", "discover"))
        self.assertEqual(data["autonomy"], {"level": "standard", "switches": []})
        for key in ("gates", "assumptions", "cost"):
            self.assertEqual(data[key], {} if key in ("gates", "cost") else [])
        self.assertEqual((data["approvals"], data["red"], data["hooks_seen"]), ([], None, False))

    def test_refusals(self):
        with self.assertRaises(UsageError) as cm:
            state.create(self.root, "FEAT-007", "Again", "standard")
        self.assertIn("already exists", str(cm.exception))
        for args in (("FEAT-x", "T", "standard"), ("FEAT-009", "T", "reckless"), ("FEAT-009", "   ", "standard")):
            with self.subTest(args=args):
                with self.assertRaises(UsageError):
                    state.create(self.root, *args)

    def test_a_feature_directory_without_state_gives_a_helpful_message(self):
        (store.features_dir(self.root) / "FEAT-010-bare").mkdir()
        for action in (lambda d: state.load(d), lambda d: state.add_cost(d, "bind", 1, 1.0)):
            with self.assertRaises(UsageError) as cm:
                action(store.features_dir(self.root) / "FEAT-010-bare")
            self.assertIn("bdd state init", str(cm.exception))


class HooksSeenTest(ProjectCase):
    def test_the_fact_is_copied_into_the_state_one_way_only(self):
        self.assertFalse(state.observe_hooks(self.root, self.feature_dir))      # nothing has run hooks yet
        enforcement.touch(self.root, "s1")
        self.assertTrue(state.observe_hooks(self.root, self.feature_dir))
        self.assertTrue(state.load(self.feature_dir)["hooks_seen"])
        # Removing every marker does not make the feature forget that hooks ran while it was built.
        for marker in enforcement.marker_dir(self.root).iterdir():
            marker.unlink()
        self.assertFalse(enforcement.hooks_seen(self.root))
        self.assertTrue(state.observe_hooks(self.root, self.feature_dir))

    def test_states_written_before_the_field_existed_read_as_not_seen(self):
        data = state.load(self.feature_dir)
        data.pop("hooks_seen")
        store.write_json(state.path_of(self.feature_dir), data)
        self.assertFalse(state.observe_hooks(self.root, self.feature_dir))


class AssumptionCostModeTest(ProjectCase):
    def test_assumption_ids_follow_the_feature_number(self):
        first = state.add_assumption(self.feature_dir, "Discount applies before tax", "common in retail", ["after tax"])
        second = state.add_assumption(self.feature_dir, "Rounding is half-up", "default for money", [])
        self.assertEqual((first, second), ("A-007.1", "A-007.2"))
        stored = state.load(self.feature_dir)["assumptions"][0]
        self.assertEqual((stored["text"], stored["alternatives"]), ("Discount applies before tax", ["after tax"]))

    def test_assumptions_need_a_rationale(self):
        for text, why in (("x", ""), ("", "y"), ("  ", "y")):
            with self.subTest(text=text, why=why):
                with self.assertRaises(UsageError):
                    state.add_assumption(self.feature_dir, text, why, [])

    def test_cost_accumulates_per_phase(self):
        state.add_cost(self.feature_dir, "bind", 1200, 30.5)
        data = state.add_cost(self.feature_dir, "bind", 800, 10.0)
        state.add_cost(self.feature_dir, "implement", 5, 0.5)
        self.assertEqual(data["cost"]["bind"], {"tokens": 2000, "seconds": 40.5, "runs": 2})
        self.assertEqual(set(state.load(self.feature_dir)["cost"]), {"bind", "implement"})

    def test_cost_validation(self):
        for args in (("deploy", 1, 1.0), ("bind", -1, 1.0), ("bind", 1, -0.5)):
            with self.subTest(args=args):
                with self.assertRaises(UsageError):
                    state.add_cost(self.feature_dir, *args)

    def test_mode_switch_is_recorded_with_the_users_words(self):
        data = state.switch_autonomy(self.feature_dir, "autopilot", 'user said: "you decide"')
        self.assertEqual(data["autonomy"]["level"], "autopilot")
        (switch,) = data["autonomy"]["switches"]
        self.assertEqual((switch["from"], switch["to"], switch["phase"]), ("standard", "autopilot", "discover"))
        self.assertEqual(switch["reason"], 'user said: "you decide"')

    def test_mode_switch_validation(self):
        with self.assertRaises(UsageError):
            state.switch_autonomy(self.feature_dir, "standard", "no change")        # already standard
        with self.assertRaises(UsageError):
            state.switch_autonomy(self.feature_dir, "autopilot", "  ")
        with self.assertRaises(UsageError):
            state.switch_autonomy(self.feature_dir, "reckless", "why")


class NextIdTest(ProjectCase):
    def test_the_next_id_follows_the_highest_in_use(self):
        self.assertEqual(state.next_id(self.root), "FEAT-008")                      # FEAT-007 is the fixture feature
        state.create(self.root, "FEAT-012", "Gap", "standard")
        self.assertEqual(state.next_id(self.root), "FEAT-013")

    def test_a_project_without_features_starts_at_one_and_ignores_stray_folders(self):
        import shutil
        shutil.rmtree(store.features_dir(self.root))
        self.assertEqual(state.next_id(self.root), "FEAT-001")
        (store.features_dir(self.root)).mkdir(parents=True)
        (store.features_dir(self.root) / "notes").mkdir()
        (store.features_dir(self.root) / "FEAT-0042-odd").mkdir()
        self.assertEqual(state.next_id(self.root), "FEAT-043")


MAP = """# Product map

| ID | Feature | Description | Depends on | Order |
|---|---|---|---|---|
| FEAT-001 | Sign in | A shopper signs in. | - | 1 |
| FEAT-002 | Orders | A shopper orders. | FEAT-001 | 2 |
| FEAT-003 | Refunds | A shopper is refunded. | FEAT-002 | 3 |
"""


class NextIdFromMapTest(ProjectCase):
    def run_state(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(statecmd, "project_root", return_value=self.root), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = statecmd.run_state(list(argv))
        return code, out.getvalue(), err.getvalue()

    def start(self, feature_id, title):
        return self.run_state("init", feature_id, "--title", title)

    def test_the_first_map_feature_without_a_folder_comes_next_in_build_order(self):
        self.write(".bdd/product.md", MAP)
        self.assertEqual(state.next_feature(self.root), ("FEAT-001", "Sign in", ""))
        self.start("FEAT-002", "Orders")
        self.assertEqual(state.next_feature(self.root)[:2], ("FEAT-001", "Sign in"))
        self.start("FEAT-001", "Sign in")
        self.assertEqual(state.next_feature(self.root)[:2], ("FEAT-003", "Refunds"))

    def test_build_order_decides_not_the_row_order_or_the_id(self):
        self.write(".bdd/product.md", MAP.replace("| - | 1 |", "| - | 9 |")
                   .replace("| FEAT-001 | 2 |", "| - | 2 |").replace("| FEAT-002 | 3 |", "| - | 3 |"))
        self.assertEqual(state.next_feature(self.root)[0], "FEAT-002")

    def test_the_command_prints_the_id_and_the_name_and_nothing_on_stderr(self):
        self.write(".bdd/product.md", MAP)
        self.assertEqual(self.run_state("next-id"), (0, "FEAT-001  Sign in\n", ""))

    def test_when_every_map_feature_is_started_the_next_id_follows_the_highest_with_a_note(self):
        self.write(".bdd/product.md", MAP)
        for feature_id, title in (("FEAT-001", "Sign in"), ("FEAT-002", "Orders"), ("FEAT-003", "Refunds")):
            self.start(feature_id, title)
        code, out, err = self.run_state("next-id")
        self.assertEqual((code, out), (0, "FEAT-008\n"))                      # FEAT-007 is the fixture feature
        self.assertIn("every feature of the map is started", err)

    def test_without_a_map_nothing_changes(self):
        self.assertEqual(state.next_feature(self.root), ("FEAT-008", "", ""))
        self.assertEqual(self.run_state("next-id"), (0, "FEAT-008\n", ""))
        self.assertEqual(self.start("FEAT-020", "Anything")[2], "")

    def test_a_malformed_map_is_ignored_with_a_warning_and_never_an_error(self):
        broken = ("| ID | Feature |\n|---|---|\n| X1 | Oops |\n", "no table at all\n",
                  MAP.replace("| FEAT-002 | Orders |", "| FEAT-001 | Orders |"), MAP.replace("| 3 |", "| later |"))
        for text in broken:
            with self.subTest(text=text[:30]):
                self.write(".bdd/product.md", text)
                code, out, err = self.run_state("next-id")
                self.assertEqual((code, out), (0, "FEAT-008\n"))
                self.assertIn("the feature map is ignored", err)
        self.assertEqual(self.start("FEAT-050", "X")[0], 0)

    def test_a_map_that_cannot_be_read_is_ignored_too(self):
        (self.root / ".bdd" / "product.md").write_bytes(bytes([255, 254, 0, 128]))
        code, out, err = self.run_state("next-id")
        self.assertEqual((code, out), (0, "FEAT-008\n"))
        self.assertIn("the feature map is ignored", err)

    def test_a_name_that_is_not_plain_text_is_not_echoed(self):
        self.write(".bdd/product.md", MAP.replace("Sign in", 'Sign "in" now'))
        self.assertEqual(self.run_state("next-id"), (0, "FEAT-001\n", ""))

    def test_an_id_outside_the_map_is_created_with_a_warning(self):
        self.write(".bdd/product.md", MAP)
        code, out, err = self.start("FEAT-009", "Extra")
        self.assertEqual(code, 0)
        self.assertTrue((store.features_dir(self.root) / "FEAT-009-extra").is_dir())
        self.assertIn("FEAT-009 is not in the feature map", err)
        self.assertIn("/greenlight:change design", err)

    def test_a_map_id_with_another_title_prints_the_maps_name_and_a_matching_title_is_quiet(self):
        self.write(".bdd/product.md", MAP)
        self.assertIn("calls FEAT-002 'Orders'", self.start("FEAT-002", "Checkout")[2])
        self.assertEqual(self.start("FEAT-001", "sign IN")[2], "")

    def test_outside_map_gives_an_id_no_map_feature_uses(self):
        self.write(".bdd/product.md", MAP)
        self.assertEqual(self.run_state("next-id", "--outside-map"), (0, "FEAT-008\n", ""))
        self.write(".bdd/product.md", MAP.replace("FEAT-003", "FEAT-012"))
        self.assertEqual(self.run_state("next-id", "--outside-map")[1], "FEAT-013\n")

    def test_the_same_number_written_two_ways_is_one_id_and_an_odd_digit_is_no_order(self):
        for text in (MAP.replace("| FEAT-003 |", "| FEAT-2 |"), MAP.replace("| 3 |", "| " + chr(178) + " |")):
            self.write(".bdd/product.md", text)
            code, out, err = self.run_state("next-id")
            self.assertEqual((code, out), (0, "FEAT-008\n"))
            self.assertIn("the feature map is ignored", err)

    def test_a_name_that_is_not_plain_text_is_not_quoted_in_the_title_warning(self):
        self.write(".bdd/product.md", MAP.replace("Sign in", 'Sign "in"'))
        self.assertIn("gives FEAT-001 another name", self.start("FEAT-001", "Entry")[2])

    def test_an_adoption_is_not_checked_against_the_map(self):
        self.write(".bdd/product.md", MAP)
        self.assertEqual(self.run_state("init", "FEAT-030", "--title", "Legacy", "--adopt")[2], "")


if __name__ == "__main__":
    unittest.main()
