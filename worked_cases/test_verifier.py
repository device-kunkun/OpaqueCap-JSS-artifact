"""Sensitivity of the semantic checks when a copy of the evidence is changed."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from verify import HERE, check_case, check_inventory, read


class EvidenceChanges(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / "data"
        shutil.copytree(HERE / "data", self.data)

    def change(self, rel, update):
        path = self.data / rel
        value = read(path)
        update(value)
        path.write_text(json.dumps(value), encoding="utf8")

    def test_unmodified(self):
        check_inventory(self.data)
        for case in ("M02", "M01"):
            self.assertEqual(len(check_case(self.data, case)), 4)

    def test_wrong_expected(self):
        self.change("M02/expected.json", lambda value: value.update(title="changed"))
        with self.assertRaisesRegex(ValueError, "upstream fixture"):
            check_case(self.data, "M02")

    def test_get_loses_native_metadata(self):
        self.change("M01/direct/get.body.json", lambda item: item.pop("importance"))
        with self.assertRaisesRegex(ValueError, "GET business projection"):
            check_case(self.data, "M01")

    def test_wrong_gated_readback(self):
        cell = self.data / "M02"
        shutil.copyfile(cell / "direct/get.body.json", cell / "C_rocc/get.body.json")
        with self.assertRaisesRegex(ValueError, "resource identities"):
            check_case(self.data, "M02")

    def test_missing_blocked_store_evidence(self):
        path = self.data / "M01/B_rc2c/store.json"
        path.unlink()
        with self.assertRaisesRegex(ValueError, "incomplete or extra"):
            check_inventory(self.data)

    def test_nonempty_store_after_no_write(self):
        records = read(self.data / "M01/direct/store.json")["rows"]
        self.change("M01/C_rocc/store.json", lambda item: item.update(rows=records))
        with self.assertRaisesRegex(ValueError, "store changed"):
            check_case(self.data, "M01")

    def test_cached_explicit_deny_instead_of_abstention(self):
        path = self.data / "M01/records.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        next(r for r in rows if r["arm"] == "C_rocc")["authorization"] = "DENY"
        path.write_text("\n".join(map(json.dumps, rows)), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "contract decisions"):
            check_case(self.data, "M01")


if __name__ == "__main__":
    unittest.main()
