"""Recount the upstream compatibility and current-path measurements in this directory."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
ARMS = ("direct", "A_rc2", "B_rc2c", "C_rocc")
FAMILIES = {"mneme": ("J1", "J2", "J3", "J4"), "radicale": ("R1", "R2", "R3", "R4")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(name):
    with (BASE / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def percentile(values, pct):
    ordered = sorted(values)
    at = (len(values) - 1) * (pct / 100.0)
    lo, hi = math.floor(at), math.ceil(at)
    return ordered[lo] + (at - lo) * (ordered[hi] - ordered[lo])


def compatibility(protocol):
    cases = {(item["project"], item["case"]) for item in protocol["compat_cases"]}
    require(len(cases) == len(protocol["compat_cases"]), "Repeated item in frozen compatibility roster")
    expected = {(p, c, a) for p, c in cases for a in ARMS}
    frozen_hashes = {(item["project"], item["case"]): item["body_sha256"] for item in protocol["compat_cases"]}
    observed = {}
    for row in records("upstream_compatibility.csv"):
        key = (row["project"], row["case"], row["arm"])
        require(key in expected and key not in observed, f"Unexpected or duplicate compatibility row {key}")
        require(row["outcome"] in protocol["compat_statuses"], f"Unknown outcome at {key}")
        require(row["frozen_body_sha256"] == frozen_hashes[key[:2]], f"Body changed for {key}")
        if row["outcome"] == "UNVERIFIABLE":
            require(row["coverage"] == "UNVERIFIABLE" and row["auth"] == "NOT_EVALUATED"
                    and row["delivered"] == "0", f"Unsupported input marked as delivered at {key}")
        if row["outcome"] == "OWN_PARSER_ERROR":
            require(row["delivered"] == "0" and row["arm"] == "A_rc2", f"Unexpected parser-error state at {key}")
        if row["outcome"] == "BUSINESS_OK":
            require(row["delivered"] == "1" and row["verified"] == "1"
                    and row["write_status"] == "201" and row["get_status"] == "200", f"Unverified success at {key}")
        observed[key] = row
    require(set(observed) == expected, "Missing compatibility record")
    counts = {}
    for project in FAMILIES:
        for arm in ARMS:
            rows = [r for (p, case, a), r in observed.items() if p == project and a == arm]
            on_native = [r for r in rows if observed[(project, r["case"], "direct")]["outcome"] == "BUSINESS_OK"]
            counts[project+"/"+arm] = {"selected":len(rows), "native_ok":len(on_native),
                                       "outcomes":dict(Counter(r["outcome"] for r in rows)),
                                       "native_ok_subset":dict(Counter(r["outcome"] for r in on_native))}
    return counts


def timing(protocol):
    blocks = protocol["timing_blocks"]
    modes = protocol["timing_repetitions"]
    expected = {(p, b, m, f, i, a) for p, fs in FAMILIES.items()
                for f in fs for b in blocks for m, reps in modes.items()
                for i in range(1, reps + 1) for a in ARMS}
    seen = set()
    samples = defaultdict(list)
    paired = defaultdict(set)
    for row in records("current_timing.csv"):
        p, b, m, f, i, a = (row["project"], int(row["block"]), row["mode"], row["family"],
                             int(row["rep"]), row["arm"])
        key = p, b, m, f, i, a
        require(key in expected and key not in seen, f"Unexpected or duplicate timing row {key}")
        seen.add(key)
        require(row["verified"] == "1", f"Success-path verification missing at {key}")
        ns = int(row["duration_ns"])
        require(ns > 0, f"Missing positive duration {key}")
        digest = row["request_digest"]
        require(len(digest) == 64 and set(digest) <= set("0123456789abcdef"), f"Invalid request digest {key}")
        paired[key[:-1]].add(digest)
        samples[(p,b,m,a)].append(ns)
    require(seen == expected, "Missing timed cell")
    require(all(len(ds) == 1 for ds in paired.values()), "Request differs across paired arms")
    result = {}
    for p in FAMILIES:
        for m in modes:
            for a in ARMS:
                o = {"n":sum(len(samples[(p,b,m,a)]) for b in blocks)}
                for q in (50,95):
                    per_block = [percentile(samples[(p,b,m,a)], q) / 1e6 for b in blocks]
                    direct = [percentile(samples[(p,b,m,"direct")], q) / 1e6 for b in blocks]
                    o[f"p{q}_ms"] = statistics.median(per_block)
                    o[f"p{q}_block_range_ms"] = [min(per_block), max(per_block)]
                    o[f"difference_to_direct_p{q}_ms"] = statistics.median(x-y for x,y in zip(per_block,direct))
                    conventional = [percentile(samples[(p,b,m,"B_rc2c")], q) / 1e6 for b in blocks]
                    paired_deltas = [x-y for x,y in zip(per_block,conventional)]
                    o[f"difference_to_contract_c2_p{q}_ms"] = statistics.median(paired_deltas)
                    o[f"difference_to_contract_c2_p{q}_range_ms"] = [min(paired_deltas), max(paired_deltas)]
                result["/".join((p,m,a))] = o
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print all counters and timing statistics")
    args = parser.parse_args()
    protocol = json.loads((BASE / "new_protocol.json").read_text(encoding="utf-8"))
    for name, expected in protocol["export_sha256"].items():
        require(hashlib.sha256((BASE / name).read_bytes()).hexdigest() == expected, f"Changed export {name}")
    report = {"compatibility": compatibility(protocol), "timing": timing(protocol)}
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for key, row in report["compatibility"].items():
            print(f"{key}: {row['native_ok_subset'].get('BUSINESS_OK', 0)}/{row['native_ok']} completed among native successes")
        for key, row in report["timing"].items():
            print(f"{key}: n={row['n']} p50={row['p50_ms']:.4f} ms p95={row['p95_ms']:.4f} ms")
        print("PASS: added experiment grids, paired timing inputs and offline summaries verified.")


if __name__ == "__main__":
    main()
