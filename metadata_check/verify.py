"""Offline audit of the sixteen within-M01 field-subset observations. Python 3.8+."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


SUBSETS = {"core": (), "tags": ("tags",), "importance": ("importance",),
           "both": ("importance", "tags")}
ARMS = ("direct", "A_rc2", "B_rc2c", "C_rocc")
CORE = {"type", "title", "content"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key " + key)
        result[key] = value
    return result


def parse(text):
    return json.loads(text, object_pairs_hook=unique_keys)


def read(path):
    return parse(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def equal_json(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def contains(value, secret):
    if isinstance(value, str):
        return secret in value
    if isinstance(value, dict):
        return any(contains(child, secret) for child in value.values())
    if isinstance(value, list):
        return any(contains(child, secret) for child in value)
    return False


def policy_roles(obj, secret):
    return {key for key, value in obj.items() if contains(value, secret)}


def verify_protocol(data):
    proto = data / "protocol"
    freeze = read(proto / "freeze.json")
    batch = read(proto / "batch_manifest.json")
    origin = read(proto / "original_cohort_origin.json")
    fixture = read(proto / "original_M01.fixture.json")
    full_body = proto / "original_M01.body.json"
    full = read(full_body)
    require(batch["freeze_sha256"] == digest(proto / "freeze.json"), "batch freeze digest")
    require(freeze["runner"] == digest(proto / "runner.py.txt"), "diagnostic runner digest")
    require(freeze["protocol"] == digest(proto / "PROTOCOL.md"), "diagnostic protocol digest")
    require(freeze["upstream_freeze"] == origin["freeze_sha256"], "original cohort freeze digest")
    require(freeze["original_runner"] == origin["runner_sha256"], "original cohort runner digest")
    require(fixture["case"] == "M01" and fixture["body_sha256"] == digest(full_body), "original M01 bytes")
    require(fixture["line"] == 119 and fixture["project"] == "mneme", "original source identity")
    require(set(full) == CORE | set(SUBSETS["both"]), "original field set")
    source_line = (proto / "upstream_line.js.txt").read_text("utf8").strip()
    match = re.fullmatch(r"body:\s*JSON\.stringify\((\{.*\})\)\s*,?", source_line)
    require(match is not None, "source line did not match the literal fixture format")
    # This literal has identifier keys, JSON scalar/array values, and no executable expressions.
    literal = re.sub(r'([,{]\s*)([A-Za-z_]\w*)(\s*:)', r'\1"\2"\3', match.group(1))
    require(equal_json(parse(literal), full), "source literal differs from full request")
    require(freeze["arms"] == list(ARMS), "frozen arm list")
    cases = {case["case"]: case for case in freeze["cases"]}
    require(len(freeze["cases"]) == len(cases) and set(cases) == set(SUBSETS), "frozen subset grid")
    require({p.name for p in (data / "requests").iterdir()} ==
            {name + ".body.json" for name in SUBSETS}, "exported request grid")
    for name, keep in SUBSETS.items():
        case = cases[name]
        path = data / "requests" / (name + ".body.json")
        expected = {k: v for k, v in full.items() if k in CORE or k in keep}
        encoded = json.dumps(expected, ensure_ascii=False, separators=(",", ":")).encode("utf8")
        require(case["body"].encode("utf8") == path.read_bytes() == encoded, name + " request bytes")
        require(sorted(expected) == case["shape"] and equal_json(expected, case["expected"]), name + " expectation")
        require(case["body_sha256"] == digest(path), name + " request digest")
        for key in ("source", "line", "source_test", "source_sha256", "project", "allowed",
                    "required", "atom", "method", "path", "ctype"):
            require(case[key] == fixture[key], name + " changed fixed source, transport or policy")
        require(case["allowed"] == case["required"] == {"content": "X"}, "frozen content policy")
        require(case["atom"] == full["content"] and policy_roles(expected, case["atom"]) == {"content"},
                name + " request authorization roles")
    require((data / "requests" / "both.body.json").read_bytes() == full_body.read_bytes(),
            "both-present differs byte-for-byte from original M01")
    return cases


def empty_collection(obs, label):
    require(obs["status"] == 200, label + " collection HTTP status")
    body = parse(obs["body"])
    require(equal_json(body.get("total"), 0) and body.get("items") == [], label + " collection not empty")


def verify_cell(directory, case, arm):
    name = directory.name
    row = read(directory / "record.json")
    require((row["case"], row["arm"], row["project"], row["body_sha256"]) ==
            (case["case"], arm, "mneme", case["body_sha256"]), name + " row binding")
    require(row["atom_present"] is True, name + " recorded atom presence")
    col = read(directory / "collection.json")
    require(isinstance(col, list) and len(col) in (1, 2), name + " collection observation count")
    empty_collection(col[0], name + " before")
    calls = row["writer_calls"]
    require(type(calls) is int and calls in (0, 1) and row["executed"] is bool(calls), name + " writer evidence")
    files = {p.name for p in directory.iterdir()}
    common = {"record.json", "collection.json"}
    new_id = None
    if calls == 1:
        require(files == common | {"write_response.txt", "readback.txt"} and len(col) == 1,
                name + " missing write/read evidence or unexpected files")
        require((row["write_status"], row["get_status"]) == (201, 200), name + " POST/GET status")
        if arm == "direct":
            require(row["coverage"] is None and row["authorization"] is None, name + " direct decision")
        else:
            require((row["coverage"], row["authorization"]) == ("COVERED", "ALLOW"), name + " admission")
        post = read(directory / "write_response.txt")
        get = read(directory / "readback.txt")
        new_id = post["id"]
        require(isinstance(new_id, str) and new_id and new_id == get.get("id") and post.get("action") == "created",
                name + " created/read identity")
        expected = case["expected"]
        for label, obj in (("POST", post), ("GET", get)):
            for key, val in expected.items():
                require(key in obj and equal_json(obj[key], val), name + " " + label + " field " + key)
            require(policy_roles(obj, case["atom"]) == {"content"}, name + " " + label + " content role")
        require(row["readback_matches"] is True, name + " cached GET check")
        outcome = "BUSINESS_OK"
    else:
        require(arm != "direct" and files == common and len(col) == 2, name + " zero-write evidence")
        empty_collection(col[1], name + " after")
        require(row.get("store_still_empty") is True and
                all(row[k] is None for k in ("write_status", "get_status", "readback_matches")),
                name + " zero-write status")
        if arm == "A_rc2":
            require(row["coverage"] is None and row["authorization"] is None and
                    row.get("exception") == "ValueError" and
                    any("unregistered memory field" in reason for reason in row["reasons"]), name + " parser observation")
            outcome = "OWN_PARSER_ERROR"
        else:
            require((row["coverage"], row["authorization"]) == ("UNVERIFIABLE", "NOT_EVALUATED") and
                    any("unknown fields: ['importance']" in reason for reason in row["reasons"]),
                    name + " contract observation")
            outcome = "UNVERIFIABLE"
    require(row["outcome"] == outcome, name + " cached outcome disagrees with observations")
    return outcome, new_id


def verify(data):
    expected_files = read(data / "sha256.json")
    actual_files = {p.relative_to(data).as_posix(): p for p in data.rglob("*") if p.is_file() and p != data / "sha256.json"}
    require(set(expected_files) == set(actual_files), "unexpected or missing data file")
    for rel, path in actual_files.items():
        require(digest(path) == expected_files[rel], "data digest mismatch for " + rel)
    cases = verify_protocol(data)
    cells = data / "cells"
    names = {name + "_" + arm for name in SUBSETS for arm in ARMS}
    require({p.name for p in cells.iterdir()} == names, "cell grid")
    outcomes = {}
    ids = []
    for name in SUBSETS:
        for arm in ARMS:
            outcome, new_id = verify_cell(cells / (name + "_" + arm), cases[name], arm)
            outcomes[name, arm] = outcome
            if new_id:
                ids.append(new_id)
    require(len(set(ids)) == len(ids), "resource identity reused across stores")
    return outcomes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", nargs="?", type=Path, default=Path(__file__).resolve().parent / "data")
    args = cli.parse_args()
    try:
        out = verify(args.data)
    except (ValueError, KeyError, TypeError, IndexError, OSError) as error:
        print("FAIL", error, file=sys.stderr)
        return 1
    print("subset", *ARMS, sep="\t")
    for name in SUBSETS:
        print(name, *(out[name, arm] for arm in ARMS), sep="\t")
    print("Verified", len(out), "cells.", dict(Counter(out.values())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
