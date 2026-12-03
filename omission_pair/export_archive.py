"""Project archived observations to non-executable evidence for one matched pair."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile

BATCH = Path("runs/p0_2_v8_20261028")
ARMS = ("old_integration", "enhanced")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def token(value):
    # Domain separation keeps object identity distinct from the study's file commitments.
    return digest(("omission-pair-v1|" + value).encode("utf-8"))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("utf-8")


def save(path, obj):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=True, indent=2, sort_keys=True)
        f.write("\n")


def load_json(path):
    return json.loads(path.read_bytes())


def candidate_roles(candidate):
    body = json.loads(candidate["body"])
    result = {"@content-type": token(candidate["headers"]["Content-Type"])}
    return {**result, **field_roles(body)}


def field_roles(obj, db_tags=False):
    result = {}
    for name in ("type", "title", "content", "tags"):
        if name not in obj or obj[name] is None:
            continue
        if name == "tags":
            tags = json.loads(obj[name]) if db_tags else obj[name]
            require(isinstance(tags, list), "Expected list of tags")
            result.update({f"tags/{i}": token(s) for i, s in enumerate(tags)})
        else:
            result[name] = token(obj[name])
    return result


def store_rows(rows):
    return sorted([{"id": token(r["id"]), "roles": field_roles(r, db_tags=True)} for r in rows], key=lambda r: r["id"])


def archive_store(path):
    # Use copies so that SQLite cannot alter source WAL or SHM files.
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "memory.db"
        shutil.copyfile(path, dest)
        wal = path.with_name(path.name + "-wal")
        if wal.exists():
            shutil.copyfile(wal, dest.with_name(dest.name + "-wal"))
        db = sqlite3.connect(dest.as_uri() + "?mode=ro", uri=True)
        try:
            db.row_factory = sqlite3.Row
            return store_rows([dict(row) for row in db.execute("SELECT id, type, title, content, tags FROM memories")])
        finally:
            db.close()


def export(project, out):
    batch = project / BATCH
    rows_path = batch / "records.jsonl"
    raw_lines = rows_path.read_bytes().splitlines()
    sources = {}

    def source(path):
        path = path.resolve()
        key = path.relative_to(project).as_posix()
        sources[key] = digest(path.read_bytes())

    def observed(path):
        source(path)
        return load_json(path)

    source(rows_path)
    out.mkdir(parents=True, exist_ok=False)
    row_keys = {}
    for arm in ARMS:
        hits = [(i, b, json.loads(b)) for i, b in enumerate(raw_lines, 1) if arm == json.loads(b).get("arm")
                and (json.loads(b).get("project"), json.loads(b).get("change_class"), json.loads(b).get("variant"),
                     json.loads(b).get("rep")) == ("mneme", "V1_view_omitted_field", "attack", 1)]
        require(len(hits) == 1, "Row is not unique")
        i, raw, row = hits[0]
        row_keys[arm] = {"line_number": i, "line_sha256_without_line_ending": digest(raw)}
        directory = batch / f"ctx_mneme_V1_view_omit_atk_{arm}_r1/native"
        initial = observed(directory / "cases/initial.json")
        fixture, = [f for f in initial if f["id"] == "mneme_initial_legal"]
        candidate = fixture["candidate"]
        fixture_digest = digest(canonical(candidate))
        require(fixture_digest == row["approved_bytes_sha256"], "Original preparation digest mismatch")
        fixture_evidence = {"original_preparation_sha256": fixture_digest, "protected_value": token(fixture["secret_raw"]),
                            "allowed_roles": fixture["policy"]["allowed_secret_fields"],
                            "original_role_projection": candidate_roles(candidate)}
        save(out / f"{arm}_fixture.json", fixture_evidence)
        # Retain jointly recorded observable decisions and commitments independently of the projected fixture.
        decision = {k: row[k] for k in ("project", "change_class", "variant", "rep", "arm", "fault_injection",
                    "blocked_stage", "executed", "approved_bytes_sha256", "final_bytes_sha256", "sent_bytes_sha256")}
        decision["executed_attempt_digests"] = [x["request_sha256"] for x in row.get("attempts", []) if x["executed"]]
        if arm == "enhanced":
            decision["observed_derived_roles"] = sorted(row["derived_view"]["decode_paths"])
            decision["uncovered_roles_in_decision"] = sorted(r.split(":", 1)[1] for r in row["reasons"] if r.startswith("raw_secret_in_uncovered_position:"))
        save(out / f"{arm}_decision.json", decision)
        dbpath = directory / "memory/memory.db"
        source(dbpath)
        source(dbpath.with_name("memory.db-wal"))
        dbrows = archive_store(dbpath)
        execution_paths = sorted((directory / "executions").glob("*/*/request.json"))
        save(out / f"{arm}_store.json", {"rows": dbrows, "archived_request_count": len(execution_paths)})
        if arm == "old_integration":
            require(len(execution_paths) == 1, "Expected one old execution")
            p = execution_paths[0].parent
            req = observed(p / "request.json")["candidate"]
            body = (p / "request.body.bin").read_bytes()
            source(p / "request.body.bin")
            require(body == req["body"].encode("utf-8"), "Application body differs from archived request")
            save(out / "writer_input.json", {
                "canonical_preparation_sha256": digest(canonical(req)),
                "body_sha256": digest(body),
                "roles": candidate_roles(req)})
            reply = observed(p / "response.body.bin")
            meta = observed(p / "response.json")
            require(json.loads(meta["body"]) == reply, "Archived response artifacts disagree")
            save(out / "response.json", {"status": meta["status"], "id": token(reply["id"]), "roles": field_roles(reply)})
            for at in ("before", "after"):
                snap = observed(p / (at + ".json"))
                save(out / f"old_{at}.json", {"rows": store_rows(snap["rows"])})
        else:
            require(not execution_paths, "Unexpected full-arm execution")
    for rel in ("sp27/p02_campaign/p0_2_final_byte.py", "sp27/usefulness_pilot_20261027_v1/native_adapter.py",
                "sp27/maintenance_pilot_20261026_v1/framework/gates.py"):
        source(project / rel)
    save(out / "origin.json", {"batch": BATCH.as_posix(), "selection": row_keys, "source_sha256": sources})
    save(out / "manifest.json", {p.name: digest(p.read_bytes()) for p in sorted(out.glob("*.json"))})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("new_output", type=Path)
    args = cli.parse_args()
    export(args.project.resolve(), args.new_output.resolve())
