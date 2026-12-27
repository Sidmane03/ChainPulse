import unittest

from chainpulse.npm import dependencies, match


class NpmTests(unittest.TestCase):
    def test_lockfile_paths_and_alias(self):
        lock = {"lockfileVersion": 3, "packages": {
            "": {}, "node_modules/@a/b": {"version": "1.0.0"},
            "node_modules/x/node_modules/@a/b": {"version": "2.0.0"},
            "node_modules/shortcut": {"name": "@a/b", "version": "1.0.0"},
            "node_modules/git": {"version": "2.0.0", "resolved": "git+https://example.org/x"},
            "node_modules/local": {"link": True}, "node_modules/bad": {"version": "^1.0.0"},
            "node_modules/private": {"version": "1.0.0", "resolved": "https://private.test/pkg"},
        }}
        rows, skipped = dependencies(lock)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows["@a/b", "1.0.0"]), 2)
        self.assertEqual(rows["@a/b", "2.0.0"], ["node_modules/x/node_modules/@a/b"])
        self.assertEqual(len(skipped), 4)
        for invalid in (None, {}, {"lockfileVersion": 2}, {"lockfileVersion": 3}):
            with self.assertRaises(ValueError):
                dependencies(invalid)

    def test_interval_boundaries(self):
        events = [{"introduced": "0"}, {"fixed": "1.0.0"}, {"introduced": "1.5.0"},
                  {"last_affected": "2.0.0"}, {"introduced": "3.0.0"}, {"limit": "4.0.0"}]
        data = {"ranges": [{"type": "SEMVER", "events": events}]}
        for version in ("0.0.0-alpha", "1.0.0-rc.1", "1.5.0", "2.0.0", "3.2.0"):
            self.assertEqual(match(version, data), ({"events": events}, None))
        for version in ("1.0.0", "1.0.0+build", "1.4.0", "2.0.1", "4.0.0"):
            self.assertEqual(match(version, data), (None, None))

    def test_invalid_registry_urls_do_not_echo_private_values(self):
        for url in ("https://[private]/pkg", "https://registry.npmjs.org:private/pkg",
                    "https://registry.npmjs.org:8080/pkg"):
            rows, skipped = dependencies({"lockfileVersion": 3, "packages": {
                "": {}, "node_modules/x": {"version": "1.0.0", "resolved": url}}})
            self.assertFalse(rows)
            self.assertEqual(len(skipped), 1)
            self.assertNotIn("private", str(skipped))

    def test_lists_and_unknown(self):
        self.assertEqual(match("1.0.0", {"versions": ["1.0.0"]}), ({"listed": "1.0.0"}, None))
        for case in ({}, {"ranges": [{"type": "GIT"}]},
                     {"ranges": [{"type": "SEMVER", "events": [{"introduced": "?"}]}]}):
            evidence, reason = match("1.0.0", case)
            self.assertIsNone(evidence)
            self.assertTrue(reason)

    def test_open_start_limits_and_conflicting_events(self):
        def check(events):
            return match("1.0.0", {"ranges": [{"type": "SEMVER", "events": events}]})

        start = {"introduced": "0"}
        closed = [start, {"limit": "1.0.0"}]
        self.assertEqual(check(closed), (None, None))
        for events in ([start], [*closed, {"limit": "*"}], [*closed, {"limit": "1.1.0"}]):
            self.assertEqual(check(events), ({"events": events}, None))
        for events in ([], [{"limit": "*"}], [start, {"limit": "bad"}],
                       [start, {"fixed": "2.0.0"}, {"last_affected": "2.0.0"}]):
            self.assertIn("invalid", check(events)[1])
