"""Counterexamples against the audit. Skip release hashes to reach semantic checks."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from verify import audit

SOURCE=Path(__file__).resolve().parent


class EvidenceChanges(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        shutil.copytree(SOURCE/"data",self.root/"data")
        self.file=self.root/"data/cells.json"
        self.rows=json.loads(self.file.read_bytes())

    def reject(self, text):
        self.file.write_text(json.dumps(self.rows),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,text):
            audit(self.root,check_inventory=False)

    def test_duplicate(self):
        self.rows[-1]=self.rows[0]
        self.reject("Incomplete or duplicate")

    def test_wrong_policy_for_an_arm(self):
        sample=next(r for r in self.rows if r["arm"]=="new_oc")
        sample["decisions"]["revoke_required"]["policy"]["allowed_roles"]=[]
        self.reject("Different policy inputs")

    def test_missing_get_value(self):
        sample=next(r for r in self.rows if r["arm"]=="direct" and r["project"]=="mneme" and r["readback_matches"])
        path=self.root/"data/cells"/(sample["case"]+"_direct")/"readback.txt"
        obj=json.loads(path.read_bytes())
        obj["title"]="different ordinary business title"
        path.write_text(json.dumps(obj),encoding="utf-8")
        self.reject("Recorded outcome disagrees")

    def test_substitute_writer(self):
        sample=next(r for r in self.rows if r["writer_calls"]==1 and r["arm"]=="old_c2")
        path=self.root/"data/cells"/(sample["case"]+"_"+sample["arm"])/"writer_body.bin"
        path.write_bytes(path.read_bytes()+b" ")
        self.reject("Writer differed")

    def test_missing_empty_store_observation(self):
        sample=next(r for r in self.rows if r["writer_calls"]==0)
        path=self.root/"data/cells"/(sample["case"]+"_"+sample["arm"])/"collection.json"
        probes=json.loads(path.read_bytes())
        path.write_text(json.dumps(probes[:1]),encoding="utf-8")
        self.reject("Missing fresh/blocked-store observation")

    def test_silent_network_control(self):
        sample=next(r for r in self.rows if r["arm"]=="new_c2")
        sample["decisions"]["revoke_all"]["network_attempts"]=1
        self.reject("inconsistent control inputs")

if __name__=="__main__":
    unittest.main()
