import copy
import contextlib
import io
import unittest

import runbench
import benchpage


class ArenaMeasurementStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pinned = runbench.load_results(runbench.RESULTS_JSON)

    def results_without_arena(self):
        """Build native frame results without arena timings or teardown validation."""
        doc = copy.deepcopy(self.pinned)
        doc["config"]["addressing"] = "native"
        doc["config"]["scope_frames"] = True
        doc["config"]["fixed_guard"] = True
        doc["config"].pop("tree_teardown_checksum", None)
        for test in doc["tests"]:
            if test["id"] in ("Test 1", "Test 3"):
                test["rows"] = [row for row in test["rows"]
                                if row["label"] != "Zane (four-owner scope frames)"]
                test["rows"].append({"label": "Zane (four-owner scope frames)",
                                     "samples_ns": [1000.0] * 20})
            if test["id"] in ("Test 8", "Test 10"):
                test["rows"] = [r for r in test["rows"]
                                if not r["label"].startswith("Arena")]
        return doc

    def rendered(self, doc):
        return runbench.build_page(doc, {})["tests"]

    @staticmethod
    def rows(test, timed):
        """The first chart's rows, timed or eliminated."""
        return [row for row in test["views"][0]["rows"] if ("value" in row) == timed]

    def test_missing_arena_is_reported_without_a_zero_or_eliminated_row(self):
        doc = self.results_without_arena()
        rendered = self.rendered(doc)
        for index in (7, 9):
            test = rendered[index]
            self.assertTrue(any("Not measured" in w for w in test["warnings"]))
            self.assertFalse(any(row["name"].startswith("Arena") for row in self.rows(test, True)))
            self.assertFalse(any(row["name"].startswith("Arena") for row in self.rows(test, False)))
            self.assertTrue(all(row["value"] > 0 for row in self.rows(test, True)))
        self.assertIn("Not measured", runbench.render_text(doc))

    def test_fresh_full_suite_clears_the_missing_measurement_status(self):
        doc = self.results_without_arena()
        doc["config"]["tree_teardown_checksum"] = True
        labels = {"Test 8": "Arena (bump + end-of-run reset)",
                  "Test 10": "Arena cascade visit + bulk reset"}
        for test in doc["tests"]:
            if test["id"] in labels:
                test["rows"].append({"label": labels[test["id"]],
                                     "samples_ns": [1000.0] * 20})
                self.assertEqual(runbench.measurement_notes(test, doc["config"]), [])
        for index in (7, 9):
            test = self.rendered(doc)[index]
            self.assertEqual(test["warnings"], [])
            arena = next(row for row in self.rows(test, True)
                         if row["name"].startswith("Arena"))
            self.assertAlmostEqual(arena["value"], 1e-6)
            self.assertFalse(arena["zane"])

    def test_eliminated_arena_is_still_reported_as_unmeasured(self):
        """An eliminated required row must not satisfy the timing requirement."""
        doc = self.results_without_arena()
        doc["config"]["tree_teardown_checksum"] = True
        labels = {"Test 8": "Arena (bump + end-of-run reset)",
                  "Test 10": "Arena cascade visit + bulk reset"}
        for test in doc["tests"]:
            if test["id"] in labels:
                test["rows"].append({"label": labels[test["id"]], "eliminated": True})
                notes = runbench.measurement_notes(test, doc["config"])
                self.assertEqual(len(notes), 1)
                self.assertIn("Not measured", notes[0])
                self.assertIn(labels[test["id"]], notes[0])
        for index in (7, 9):
            rendered = self.rendered(doc)[index]
            self.assertTrue(any("Not measured" in w for w in rendered["warnings"]))
            self.assertFalse(any(row["name"].startswith("Arena") for row in self.rows(rendered, True)))
            self.assertTrue(any(row["name"].startswith("Arena") for row in self.rows(rendered, False)))
        self.assertEqual(runbench.render_text(doc).count("Not measured"), 2)
        html = benchpage.render(runbench.build_page(doc, {}))
        self.assertEqual(html.count("Not measured"), 2)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            runbench.report(doc, {})
        self.assertEqual(output.getvalue().count("Not measured"), 2)

    def test_arena_only_patch_does_not_hide_an_old_teardown_protocol(self):
        doc = self.results_without_arena()
        tree = next(t for t in doc["tests"] if t["id"] == "Test 10")
        tree["rows"].append({"label": "Arena cascade visit + bulk reset",
                              "samples_ns": [1000.0] * 20})
        notes = runbench.measurement_notes(tree, doc["config"])
        self.assertEqual(len(notes), 1)
        self.assertIn("predate the checksum", notes[0])


class AddressingMeasurementStatusTests(unittest.TestCase):
    def test_legacy_timings_are_marked_as_the_earlier_model_without_changes(self):
        doc = runbench.load_results(runbench.RESULTS_JSON)
        doc["config"].pop("addressing", None)
        original = copy.deepcopy(doc)
        for test in doc["tests"]:
            notes = runbench.measurement_notes(test, doc["config"])
            self.assertTrue(any("earlier segmented-offset model" in note for note in notes))
        self.assertIn("earlier segmented-offset model", runbench.render_text(doc))
        self.assertEqual(doc, original)

    def test_native_run_does_not_carry_the_old_addressing_warning(self):
        doc = runbench.load_results(runbench.RESULTS_JSON)
        doc["config"]["addressing"] = "native"
        for test in doc["tests"]:
            notes = runbench.measurement_notes(test, doc["config"])
            self.assertFalse(any("earlier segmented-offset model" in note for note in notes))


class ScopeFrameMeasurementStatusTests(unittest.TestCase):
    def results_without_frames(self):
        """Remove frame timings and their protocol marker from the pinned results."""
        doc = runbench.load_results(runbench.RESULTS_JSON)
        doc["config"].pop("scope_frames", None)
        for test in doc["tests"]:
            if test["id"] in ("Test 1", "Test 3"):
                test["rows"] = [row for row in test["rows"]
                                if row["label"] != "Zane (four-owner scope frames)"]
        return doc

    def test_native_per_owner_run_still_requires_scope_frame_measurements(self):
        doc = self.results_without_frames()
        doc["config"]["addressing"] = "native"
        for test in doc["tests"]:
            if test["id"] in ("Test 1", "Test 3"):
                notes = runbench.measurement_notes(test, doc["config"])
                self.assertTrue(any("Not measured" in note for note in notes))
                self.assertTrue(any("predate per-scope" in note for note in notes))
        self.assertIn("predate per-scope", runbench.render_text(doc))

    def test_scope_marker_alone_cannot_supply_missing_measurements(self):
        doc = self.results_without_frames()
        doc["config"].update(addressing="native", scope_frames=True, fixed_guard=True)
        for test in doc["tests"]:
            if test["id"] in ("Test 1", "Test 3"):
                notes = runbench.measurement_notes(test, doc["config"])
                self.assertEqual(len(notes), 1)
                self.assertIn("Not measured", notes[0])

    def test_frame_rows_and_protocol_clear_the_status(self):
        doc = self.results_without_frames()
        doc["config"].update(addressing="native", scope_frames=True, fixed_guard=True)
        for test in doc["tests"]:
            if test["id"] in ("Test 1", "Test 3"):
                test["rows"].append({"label": "Zane (four-owner scope frames)",
                                     "samples_ns": [1000.0] * 20})
                self.assertEqual(runbench.measurement_notes(test, doc["config"]), [])



class FixedGuardMeasurementStatusTests(unittest.TestCase):
    GUARDED = {"Test 1", "Test 3", "Test 7", "Test 8", "Test 9", "Test 11"}

    def test_pin_without_guard_marks_every_timed_fixed_region_test(self):
        doc = runbench.load_results(runbench.RESULTS_JSON)
        doc["config"].pop("fixed_guard", None)
        for test in doc["tests"]:
            notes = runbench.measurement_notes(test, doc["config"])
            marked = any("predate the guard region" in note for note in notes)
            self.assertEqual(marked, test["id"] in self.GUARDED, test["id"])
        self.assertIn("predate the guard region", runbench.render_text(doc))

    def test_guard_marker_clears_the_status(self):
        doc = runbench.load_results(runbench.RESULTS_JSON)
        doc["config"]["fixed_guard"] = True
        for test in doc["tests"]:
            notes = runbench.measurement_notes(test, doc["config"])
            self.assertFalse(any("predate the guard region" in note for note in notes))

if __name__ == "__main__":
    unittest.main()
