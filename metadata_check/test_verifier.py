"""Check that the offline reader rejects inconsistent evidence even with a refreshed file checksum."""

import json
from hashlib import sha256
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from verify import ARMS, SUBSETS, verify


def put(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")


def mutate(relative, transform, reason):
    with TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        copytree(Path(__file__).resolve().parent / "data", data)
        path = data / relative
        content = json.loads(path.read_bytes())
        transform(content)
        put(path, content)
        # Exercise the semantic check even after simulating a newly checksummed export.
        manifest = data / "sha256.json"
        digests = json.loads(manifest.read_bytes())
        digests[relative] = sha256(path.read_bytes()).hexdigest()
        put(manifest, digests)
        try:
            verify(data)
        except ValueError as exc:
            if reason in str(exc):
                return
            raise AssertionError("unexpected failure: " + str(exc)) from exc
        raise AssertionError("inconsistent evidence was accepted: " + relative)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    clean = verify(root / "data")
    assert set(clean) == {(name, arm) for name in SUBSETS for arm in ARMS}
    mutate("requests/tags.body.json", lambda r: r["tags"].append("extra"), "tags request bytes")
    mutate("cells/tags_C_rocc/readback.txt", lambda r: r["tags"].clear(), "GET field tags")
    mutate("cells/both_direct/readback.txt", lambda r: r.update(id="another-row"), "created/read identity")
    mutate("cells/core_B_rc2c/readback.txt", lambda r: r.update(source=r["content"]), "GET content role")
    mutate("cells/importance_C_rocc/collection.json",
           lambda r: r[1].update(body='{"items":[{"id":"unexpected"}],"total":1}'), "after collection not empty")
    mutate("cells/importance_A_rc2/record.json", lambda r: r.update(outcome="BUSINESS_OK"), "cached outcome")
    print("PASS: complete original grid and six evidence-mutation tests")
