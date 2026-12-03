"""Evidence mutations preserve the manifest, exercising semantic checks."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from verify import HERE, verify


class PairAudit(unittest.TestCase):
    def test_original(self):
        self.assertEqual(verify(HERE / "data")["persisted_unpermitted"], ["tags/1"])

    def flip(self, filename, mutate, expected):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "data"
            shutil.copytree(HERE / "data", dest)
            evidence = dest / (filename + ".json")
            value = json.loads(evidence.read_bytes())
            mutate(value)
            evidence.write_text(json.dumps(value), encoding="utf-8")
            manifest = dest / "manifest.json"
            inventory = json.loads(manifest.read_bytes())
            inventory[evidence.name] = sha256(evidence.read_bytes()).hexdigest()
            manifest.write_text(json.dumps(inventory), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, expected):
                verify(dest)

    def test_wrong_policy(self):
        self.flip("enhanced_fixture", lambda x: x["allowed_roles"].append("title"), "Task expectations")

    def test_writer_digest(self):
        self.flip("old_integration_decision", lambda x: x.update(sent_bytes_sha256="0"*64), "commitments diverge")

    def test_wrong_resource(self):
        self.flip("response", lambda x: x.update(id="0"*64), "one new row")

    def test_changed_readback_role(self):
        self.flip("response", lambda x: x["roles"].update({"tags/1":"0"*64}), "business roles differ")

    def test_generic_full_arm_denial(self):
        self.flip("enhanced_decision", lambda x: x.update(uncovered_roles_in_decision=[]), "specific recorded reason")

    def test_unexpected_dispatch(self):
        self.flip("enhanced_store", lambda x: x.update(archived_request_count=1), "Unexpected execution artifact")


if __name__ == "__main__":
    unittest.main()
