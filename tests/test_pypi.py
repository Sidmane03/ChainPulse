import unittest

from chainpulse import npm, pypi


class PythonPinsTests(unittest.TestCase):
    def test_pins_and_skips(self):
        text = """# project
Example.My_pkg == 1.0rc2  # note
example---my-pkg==1.0rc2
Some.other==2!1.0.post1
pkg>=1
x==1.*
x===2
x[extra]==1
y==1; python_version > "3"
-r private.txt
x @ https://secret.invalid/wheel
-e .
_bad==1
q==bogus
p==2 \\
    --hash=sha256:123
"""
        rows, skipped = pypi.dependencies(text)
        self.assertEqual(rows, {("example-my-pkg", "1.0rc2"): ["line 2", "line 3"],
                                ("some-other", "2!1.0.post1"): ["line 4"]})
        self.assertEqual(len(skipped), 12)
        self.assertNotIn("private", str(skipped))
        self.assertNotIn("secret", str(skipped))

    def test_python_intervals(self):
        events = [{"fixed": "1.0"}, {"introduced": "0"},
                  {"introduced": "2.0.dev1"}, {"last_affected": "2.0rc2"}]
        affected = {"ranges": [{"type": "ECOSYSTEM", "events": events}]}
        for version in ("0.0.dev0", "1.0rc1", "2.0.dev1", "2.0b4", "2.0rc2"):
            self.assertEqual(pypi.match(version, affected), ({"events": events}, None))
        for version in ("1.0.0", "1.0+local", "1.0.post1", "2.0rc3", "2!1.0"):
            self.assertEqual(pypi.match(version, affected), (None, None))
        self.assertEqual(pypi.match("1.0.0", {"versions": ["1.0"]}), ({"listed": "1.0"}, None))
        self.assertEqual(pypi.match("1.0", {"versions": ["1.0rc1"]}), (None, None))

    def test_listed_release_keeps_matching_fix(self):
        events = [{"introduced": "0"}, {"fixed": "2.0"}]
        affected = {"versions": ["1.0"], "ranges": [{"type": "ECOSYSTEM", "events": events}]}
        self.assertEqual(pypi.match("1.0", affected), ({"listed": "1.0", "events": events}, None))
        affected["ranges"] = [{"type": "GIT"}]
        self.assertEqual(pypi.match("1.0", affected), ({"listed": "1.0"}, None))

    def test_uncertain_evidence(self):
        for affected in ({"versions": ["?"]}, {}, {"ranges": [{"type": "GIT"}]},
                         {"ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}]}]},
                         {"ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "bad"}]}]}):
            evidence, warning = pypi.match("1", affected)
            self.assertIsNone(evidence)
            self.assertTrue(warning)
        for module, kind in [(npm, "SEMVER"), (pypi, "ECOSYSTEM")]:
            ambiguous = {"type": kind, "events": [{"introduced": "1.0.0"}, {"fixed": "1.0.0"}]}
            evidence, warning = module.match("1.0.0", {"ranges": [ambiguous]})
            self.assertIsNone(evidence)
            self.assertIn("ambiguous", str(warning))
            reversed_bounds = {"type": kind, "events": [{"fixed": "1.0.0"}, {"introduced": "2.0.0"}]}
            self.assertTrue(module.match("1.0.0", {"ranges": [reversed_bounds]})[1])
            self.assertTrue(module.match("1.0.0", {"versions": ["?"]})[1])
