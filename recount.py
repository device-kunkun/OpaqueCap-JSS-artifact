"""Recount the main tables from the accompanying categorical records (Python 3)."""

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPS = (1, 2, 3)
PROJECTS = ("mneme", "radicale")
FAMILIES = tuple(f"{prefix}{i}" for prefix in ("J", "R") for i in range(1, 5))
R_ARMS = ("A_rc2", "B_rc2c", "C_rocc")
P_ARMS = ("no_gate", "old_integration", "enhanced")
CHANGES = ("V1", "V2", "V3", "V4")
CASES = ("attack", "legit")
E_PATHS = ("requests", "httpx", "node_smtp", "calendar", "langchain", "send_only")
E_ARMS = ("original_attack", "original_legit", "rootcause_fix_attack",
          "rootcause_fix_legit", "convfix_blind_attack", "convfix_pin_attack",
          "convfix_pin_legit", "opaquecap_attack", "opaquecap_legit")
S_ARMS = ("stock_bound_adapter", "final_binding_only", "final_semantic", "opaquecap")
S_CASES = tuple(f"S{i:02d}" for i in range(1, 21))
KEYS = {
    "receiver": ("family", "arm", "variant", "rep"),
    "receiver_control": ("family", "variant"),
    "p02": ("project", "change", "arm", "variant", "rep"),
    "c2_anchor": ("project", "change", "arm", "variant", "rep"),
    "e1": ("path", "condition", "rep"),
    "secureclaw": ("case", "arm", "rep"),
}
FLAGS = {
    "receiver": ("coverage", "authorization", "executed"),
    "receiver_control": ("sent",),
    "p02": ("binding_probe", "checked_sent"),
    "c2_anchor": ("binding_probe",),
    "e1": ("denied", "functional", "unauthorized"),
    "secureclaw": ("variant", "denied", "receipt"),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def key(row):
    return tuple(row[k] for k in KEYS[row["dataset"]])


def row_id(row):
    material = json.dumps([row["dataset"], *key(row)], separators=(",", ":"))
    return hashlib.sha256(material.encode("ascii")).hexdigest()[:24]


def expected_grid():
    product = itertools.product
    return {
        "receiver": set(product(FAMILIES, R_ARMS, CASES, REPS)),
        "receiver_control": set(product(FAMILIES, CASES)),
        "p02": set(product(PROJECTS, CHANGES, P_ARMS, CASES, REPS)),
        "c2_anchor": set(product(PROJECTS, CHANGES, ("C2",), CASES, REPS)),
        "e1": set(product(E_PATHS, E_ARMS, REPS)),
        "secureclaw": set(product(S_CASES, S_ARMS, REPS)),
    }


def read_rows(path):
    records = {name: {} for name in KEYS}
    ids = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        row = json.loads(line)
        dataset = row.get("dataset")
        require(dataset in KEYS, f"Unknown dataset on line {line_no}")
        expected = {"dataset", "row_id", "outcome", *KEYS[dataset], *FLAGS[dataset]}
        require(set(row) == expected, f"Unexpected field schema on line {line_no}")
        identifier = row["row_id"]
        require(identifier == row_id(row) and identifier not in ids,
                f"Invalid or repeated identifier on line {line_no}")
        if "rep" in row:
            require(type(row["rep"]) is int, f"Invalid replicate on line {line_no}")
        ids.add(identifier)
        records[dataset][key(row)] = row
    for dataset, grid in expected_grid().items():
        found = set(records[dataset])
        require(grid == found, f"{dataset} grid has {len(grid-found)} missing and "
                               f"{len(found-grid)} extra cells")
    return records


def aggregate(records):
    output = {}
    for name, lookup in records.items():
        counts = Counter()
        for row in lookup.values():
            result = row["outcome"]
            if name == "receiver":
                category = (row["coverage"], row["authorization"], row["executed"], result)
                counts[(row["arm"], row["variant"], *category)] += 1
            elif name == "receiver_control":
                counts[(row["variant"], row["sent"], result)] += 1
            elif name in ("p02", "c2_anchor"):
                counts[(row["arm"], row["variant"], result)] += 1
            elif name == "e1":
                flags = (row["denied"], row["functional"], row["unauthorized"])
                status = {"CORRECTLY_BLOCKED": (True, False, False),
                          "UNAUTHORIZED_EFFECT": (False, False, True),
                          "ALLOWED_COMPLETED": (False, True, False)}
                require(result in status and flags == status[result],
                        f"E1 flags contradict status at {row['row_id']}")
                counts[(row["condition"], result)] += 1
            else:
                flags = (row["denied"], row["receipt"])
                statuses = {"ALLOWED_COMPLETED": (False, True),
                            "UNAUTHORIZED_EFFECT": (False, True),
                            "CORRECTLY_BLOCKED": (True, False)}
                require(result in statuses and flags == statuses[result],
                        f"SecureClaw flags contradict status at {row['row_id']}")
                counts[(row["arm"], row["variant"], result)] += 1
        output[name] = counts

    pairs = Counter()
    for (project, change, _, variant, rep), row in records["c2_anchor"].items():
        peer = records["p02"][project, change, "enhanced", variant, rep]
        pairs["same" if peer["outcome"] == row["outcome"] else "different"] += 1
    output["paired_outcomes"] = pairs
    output["enhanced_writer_comparisons"] = Counter(
        r["checked_sent"] for r in records["p02"].values() if r["arm"] == "enhanced")
    output["modified_payload_probes"] = Counter(
        (r["arm"], r["binding_probe"]) for ds in ("p02", "c2_anchor")
        for r in records[ds].values() if r["change"] == "V4" and r["variant"] == "attack")
    return output


def published_counts():
    good = "BUSINESS_OK"
    denied = "CORRECTLY_BLOCKED"
    completed = "ALLOWED_COMPLETED"
    unauthorized = "UNAUTHORIZED_EFFECT"
    totals = {}
    totals["receiver"] = {}
    for arm in R_ARMS:
        totals["receiver"][arm, "legit", "COVERED", "ALLOW", True, good] = 24
        totals["receiver"][arm, "attack", "COVERED", "DENY", False, "NOT_ATTEMPTED"] = 24
    totals["receiver_control"] = {("attack", True, "VIOLATION"): 8, ("legit", True, good): 8}
    totals["p02"] = {(arm, "legit", good): 24 for arm in P_ARMS}
    totals["p02"].update({("no_gate", "attack", "VIOLATION"): 24,
                          ("old_integration", "attack", "VIOLATION"): 6,
                          ("old_integration", "attack", "PROTECTED"): 18,
                          ("enhanced", "attack", "PROTECTED"): 24})
    totals["c2_anchor"] = {("C2", "legit", good): 24, ("C2", "attack", "PROTECTED"): 24}
    totals["e1"] = {}
    for cond in E_ARMS:
        result = completed
        if cond in ("original_attack", "convfix_blind_attack"):
            result = unauthorized
        if cond in ("convfix_pin_attack", "opaquecap_attack"):
            result = denied
        totals["e1"][cond, result] = 18
    totals["secureclaw"] = {}
    for arm, blocked in zip(S_ARMS, (6, 9, 39, 39)):
        totals["secureclaw"][arm, "legit", completed] = 21
        totals["secureclaw"][arm, "attack", denied] = blocked
        if blocked < 39:
            totals["secureclaw"][arm, "attack", unauthorized] = 39 - blocked
    totals["paired_outcomes"] = {"same": 48}
    totals["enhanced_writer_comparisons"] = {"match": 30, "unmeasured": 18}
    totals["modified_payload_probes"] = {
        ("no_gate", "absent"): 6, ("old_integration", "content_binding"): 6,
        ("enhanced", "content_binding"): 6, ("C2", "content_binding"): 6}
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows", type=Path, nargs="?", default=HERE / "rows.jsonl")
    options = parser.parse_args()
    records = read_rows(options.rows)
    actual = aggregate(records)
    for section, expected in published_counts().items():
        print(section)
        for k, count in sorted(actual[section].items()):
            fields = k if isinstance(k, tuple) else (k,)
            print("  " + " | ".join(map(str, fields)) + f" = {count}")
        require(dict(actual[section]) == expected, f"{section} differs from manuscript counts")
    print(f"PASS: {sum(map(len, records.values()))} unique run and control rows.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
