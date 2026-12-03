"""Optional author-side extraction from the identified compatibility archive."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


BATCH = "batch_20261125T165114964684Z"
CASES = ("M01", "M02")
ARMS = ("direct", "A_rc2", "B_rc2c", "C_rocc")
QUERY = "SELECT id, type, title, content, tags, importance FROM memories ORDER BY id"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def database_projection(source_dir):
    # WAL carries committed rows. Work on disposable copies including that file.
    inputs = [source_dir / name for name in ("memory.db", "memory.db-wal")]
    with tempfile.TemporaryDirectory() as temp:
        for src in inputs:
            shutil.copyfile(src, Path(temp) / src.name)
        uri = (Path(temp) / "memory.db").resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = [dict(row) for row in db.execute(QUERY)]
    return {"query": QUERY, "source_sha256": {p.name: digest(p) for p in inputs},
            "rows": rows}


def export(project, out):
    study = project / "sp27/jss_compatibility_20261126"
    batch = study / BATCH
    freeze_file = study / "freeze.json"
    records_file = batch / "records.jsonl"
    for path, checksum in [
        (freeze_file, "49fce08ddb1ae618a1d5eafd5042026de5292432ec7830572ca0ca7be575b5a6"),
        (records_file, "99edfba34ec54c2c1a1741e7a68ed47d62f3e01f776418222f57fa96c59d4594"),
    ]:
        if digest(path) != checksum:
            raise ValueError(f"Unexpected original archive: {path.name}")
    freeze = json.loads(freeze_file.read_bytes())
    vendor = project / "sp27/maintenance_pilot_20261026_v1/native/vendor/mneme"
    cases = {c["case"]: c for c in freeze["cases"]}
    profile = "sp27/receiver_contract_pilot_v1/profiles/mneme_json_v1.json"
    if digest(project / profile) != freeze["implementation"][profile]:
        raise ValueError("Receiver profile differs from the frozen implementation")
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(project / profile, out / "profile.json")
    shutil.copyfile(vendor / "LICENSE", out / "LICENSE-Mneme.txt")
    lines = records_file.read_bytes().splitlines(keepends=True)
    for cid in CASES:
        case = cases[cid]
        cell = out / cid
        cell.mkdir()
        # The runner passed exactly these frozen UTF-8 bytes to its HTTP client.
        (cell / "request.body.json").write_bytes(case["body"].encode())
        save(cell / "expected.json", case["expected"])
        select = ("case", "project", "source", "line", "source_test", "source_sha256", "body_sha256",
                  "atom", "required", "allowed", "method", "path", "ctype")
        save(cell / "fixture.json", {k: case[k] for k in select})
        upstream = vendor / case["source"]
        if digest(upstream) != case["source_sha256"]:
            raise ValueError("Upstream tests do not match frozen tests")
        extracted = upstream.read_bytes().splitlines(keepends=True)[case["line"] - 1]
        (cell / "upstream_line.js.txt").write_bytes(extracted)
        subset = [line for line in lines if json.loads(line)["case"] == cid]
        if [json.loads(line)["arm"] for line in subset] != list(ARMS):
            raise ValueError("Unexpected source grid")
        (cell / "records.jsonl").write_bytes(b"".join(subset))
        for arm in ARMS:
            original = batch / f"{cid}_{arm}"
            target = cell / arm
            target.mkdir()
            for source_name, dest_name in [("write_response.txt", "post.body.json"),
                                           ("readback.txt", "get.body.json")]:
                if (original / source_name).is_file():
                    shutil.copyfile(original / source_name, target / dest_name)
            save(target / "store.json", database_projection(original / "service/memory"))
    save(out / "origin.json", dict(batch=BATCH, upstream="https://github.com/slow-stack/mneme",
         revision=freeze["mneme_revision"], freeze_sha256=digest(freeze_file),
         records_sha256=digest(records_file), runner_sha256=digest(study / "run_compatibility.py"),
         profile_sha256=freeze["implementation"][profile]))
    items = sorted(path for path in out.rglob("*") if path.is_file())
    save(out / "sha256.json", {path.relative_to(out).as_posix(): digest(path) for path in items})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_root", type=Path)
    parser.add_argument("new_data_directory", type=Path)
    args = parser.parse_args()
    export(args.archive_root, args.new_data_directory)
