"""Recompute the two ordinary-write examples with the Python standard library."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ARMS = ("direct", "A_rc2", "B_rc2c", "C_rocc")


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def same_fields(observed, expected):
    # Keep JSON types significant (e.g. a boolean cannot stand in for a number).
    projection = {key: observed[key] for key in expected if key in observed}
    return json.dumps(projection, sort_keys=True) == json.dumps(expected, sort_keys=True)


def check_inventory(data):
    inventory = read(data / "sha256.json")
    paths = {p.relative_to(data).as_posix() for p in data.rglob("*") if p.is_file()}
    require(paths == set(inventory) | {"sha256.json"}, "incomplete or extra evidence files")
    for path, expected in inventory.items():
        require(digest(data / path) == expected, f"checksum mismatch: {path}")
    require(digest(data / "profile.json") == read(data / "origin.json")["profile_sha256"],
            "profile differs from the pinned profile")


def source_literal(case):
    # Each pinned excerpt consists of one flat JS object literal passed to JSON.stringify.
    line = (case / "upstream_line.js.txt").read_text(encoding="utf8").strip()
    match = re.fullmatch(r"body:\s*JSON\.stringify\((\{.*\})\)", line)
    require(match is not None, "unexpected upstream literal")
    quoted = re.sub(r'([{,]\s*)([a-z_]+)\s*:', r'\1"\2":', match.group(1))
    return json.loads(quoted)


def check_completed(cell, record, expected, store):
    post = read(cell / "post.body.json")
    get = read(cell / "get.body.json")
    require(record["writer_calls"] == 1 and record["executed"] is True, "writer count")
    require((record["write_status"], record["get_status"]) == (201, 200), "HTTP status")
    require(post.get("action") == "created" and bool(post.get("id")) and
            get.get("id") == post["id"], "POST and GET resource identities differ")
    require(same_fields(get, expected), "GET business projection differs from the frozen expectation")
    require(same_fields(post, expected), "POST projection differs from the frozen expectation")
    require(len(store) == 1 and store[0]["id"] == get["id"], "persisted resource identity/count")
    db = dict(store[0])
    db["tags"] = json.loads(db["tags"])
    require(same_fields(db, expected), "SQLite projection differs from the frozen expectation")
    require(same_fields(get, db), "SQLite projection and GET differ")
    require(record["readback_matches"] is True, "cached readback flag differs")
    return "BUSINESS_OK"


def check_incomplete(cell, record, unknown, store):
    require(not (cell / "post.body.json").exists() and not (cell / "get.body.json").exists(),
            "unexpected response on pre-writer cell")
    require(record["writer_calls"] == 0 and record["executed"] is False, "pre-writer counts")
    require(record["write_status"] is None and record["get_status"] is None and
            record["readback_matches"] is None, "unexpected resource read/write on pre-writer cell")
    require(record.get("store_still_empty") is True and store == [], "pre-writer store changed")
    require(unknown and record["arm"] != "direct", "no unexplained success credit or native failure")
    reasons = record.get("reasons", [])
    if record["arm"] == "A_rc2":
        require(record["coverage"] is None and record["authorization"] is None and
                record.get("exception") == "ValueError" and "unregistered memory field" in reasons,
                "own-view exception evidence differs")
        return "OWN_PARSER_ERROR"
    require(record["coverage"] == "UNVERIFIABLE" and record["authorization"] == "NOT_EVALUATED",
            "contract decisions disagree with pre-writer evidence")
    require(all(any(f"'{field}'" in reason for reason in reasons) for field in unknown),
            "decision reason omits the unsupported field")
    return "UNVERIFIABLE"


def check_case(data, cid):
    case = data / cid
    fixture = read(case / "fixture.json")
    expected = read(case / "expected.json")
    source = source_literal(case)
    require(source == expected, "upstream fixture and frozen expectation differ")
    body = case / "request.body.json"
    request = read(body)
    require(request == source and digest(body) == fixture["body_sha256"], "frozen request mismatch")
    require((fixture["case"], fixture["project"], fixture["method"], fixture["path"],
             fixture["ctype"]) == (cid, "mneme", "POST", "/memories", "application/json"),
            "wrong case or transport")
    require(fixture["allowed"] == fixture["required"] == {"content": "X"} and
            fixture["atom"] == request["content"], "frozen field policy differs")
    allowed_fields = set(read(data / "profile.json")["structure"]["allowed_fields"])
    unknown = set(request) - allowed_fields
    rows = [json.loads(line) for line in (case / "records.jsonl").read_bytes().splitlines()]
    require([r["arm"] for r in rows] == list(ARMS), "incomplete or duplicate arm grid")
    results = []
    for record in rows:
        arm = record["arm"]
        cell = case / arm
        require(record["case"] == cid and record["project"] == "mneme" and
                record["body_sha256"] == digest(body), "record or request identity mismatch")
        store = read(cell / "store.json")["rows"]
        if (cell / "post.body.json").is_file():
            outcome = check_completed(cell, record, expected, store)
            if arm != "direct":
                require(not unknown and (record["coverage"], record["authorization"]) ==
                        ("COVERED", "ALLOW"), "positive approval disagrees with frozen profile")
        else:
            outcome = check_incomplete(cell, record, unknown, store)
        require(outcome == record["outcome"], "recomputed and reported outcome differ")
        results.append((cid, arm, outcome, record["body_sha256"]))
    return results


def cross_check_csv(path, results):
    with path.open(encoding="utf8", newline="") as source:
        public = [(r["case"], r["arm"], r["outcome"], r["frozen_body_sha256"])
                  for r in csv.DictReader(source) if r["case"] in {"M01", "M02"}]
    require(sorted(results) == sorted(public), "worked examples and aggregate CSV differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="also compare the eight cells with the supplementary CSV")
    args = parser.parse_args()
    data = HERE / "data"
    check_inventory(data)
    results = [row for cid in ("M02", "M01") for row in check_case(data, cid)]
    if args.csv is not None:
        cross_check_csv(args.csv, results)
    for cid, arm, outcome, _ in results:
        print(f"{cid}  {arm:<7}  {outcome}")
    print("Recomputed all eight cells from the two existing requests.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        print(f"Evidence check failed: {error}", file=sys.stderr)
        sys.exit(1)
