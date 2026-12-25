import unittest
from copy import deepcopy

from chainpulse import history
from examples.dashboard_demo import PROJECT, build


class HistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = sorted(build(), key=lambda row: row["observed_at"])

    def test_complete_baseline_and_gap(self):
        first, partial, last = self.rows
        data = history.timeline(PROJECT, reversed(self.rows))
        a, b, c = data["scans"]
        self.assertNotIn("changes", a)
        self.assertNotIn("counts", b)
        self.assertNotIn("changes", b)
        self.assertEqual(partial["coverage_counts"]["PyPI"]["skipped"], 1)
        self.assertEqual(c["before"], first["scan_id"])
        self.assertEqual(sum(a["counts"].values()), 7)
        self.assertEqual(c["counts"]["Malicious"], 1)
        self.assertEqual({k: len(v) for k, v in c["changes"].items()},
                         {"new": 2, "persistent": 6, "gone": 1})
        gone, = c["changes"]["gone"]
        self.assertEqual(first["findings"][gone]["package"], "legacy-cart")
        fixed, = [d for d in last["dependencies"] if d["package"] == "legacy-cart"]
        self.assertEqual((fixed["version"], fixed["matches"]), ("2.0.0", 0))
        router, = [f for f in last["findings"] if f["package"] == "relay-router"]
        self.assertEqual(len(router["sources"]), 2)
        with self.assertRaises(ValueError):
            history.compare(first, partial)

    def test_no_cross_project_or_legacy_comparison(self):
        first, _, last = self.rows
        other = first | {"project_id": "other"}
        legacy = first.copy()
        del legacy["coverage_counts"]
        data = history.timeline(PROJECT, [other, legacy, last])
        self.assertEqual(data["legacy"], 1)
        self.assertEqual(len(data["scans"]), 1)
        self.assertNotIn("changes", data["scans"][0])
        with self.assertRaises(ValueError):
            history.timeline(PROJECT, [other, last], other["scan_id"])
        with self.assertRaises(ValueError):
            history.compare(other, last)
        self.assertEqual(history.timeline(PROJECT, self.rows, first["scan_id"])["report"], first)

    def test_alias_survives_display_change_but_identity_is_version_specific(self):
        before = self.rows[0]
        after = deepcopy(before)
        item = after["findings"][0]
        item.update(group="NEW", sources=[{"id": "NEW", "aliases": [item["group"]]}])
        self.assertEqual(history.compare(before, after)["new"], [])
        for field in ("ecosystem", "package", "version"):
            with self.subTest(field=field):
                item[field] += "2"
                change = history.compare(before, after)
                self.assertEqual(change["new"], [0])
                self.assertEqual(change["gone"], [0])
                item[field] = item[field][:-1]
