import json
import tempfile
import unittest
from pathlib import Path

from chainpulse.sample import IDS, load_demo, validate_record


class SampleTests(unittest.TestCase):
    def test_five_real_records(self):
        records = load_demo()
        self.assertEqual(set(records), set(IDS))
        for key, record in records.items():
            validate_record(key, record)
        ecosystems = {item["package"]["ecosystem"] for item in records[IDS[0]]["affected"]}
        self.assertTrue({"npm", "RubyGems"} <= ecosystems)

    def test_missing_duplicate_or_invalid_membership(self):
        rows = list(load_demo().values())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.json"
            for sample in (rows[:-1], [*rows[:-1], rows[0]], [*rows[:-1], None]):
                path.write_text(json.dumps({"records": sample}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_demo(path)

    def test_dates_and_identity(self):
        record = load_demo()[IDS[0]]
        record.pop("published", None)
        validate_record(IDS[0], record)
        for edit in ({"id": IDS[1]}, {"modified": "2020-02-31T00:00:00Z"},
                     {"published": "yesterday"}, {"affected": []}, {"modified": None}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                validate_record(IDS[0], record | edit)
        record.pop("affected")
        validate_record(IDS[0], record | {"withdrawn": "2025-01-01T00:00:00Z"})
