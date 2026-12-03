"""Optionally recreate the paper's categorical export from the authors' archive."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from recount import aggregate, published_counts, read_rows, require, row_id

SOURCES = {
    "receiver": "sp27/receiver_contract_pilot_v1/formal/batch_20261106_021439/results.json",
    "p02": "runs/p0_2_v8_20261028/records.jsonl",
    "c2_anchor": "runs/p1_1_v8_20261028/records.jsonl",
    "e1": "runs/e1_six_paths_reviewfix_v1_20261022/records.jsonl",
    "secureclaw": "sp27/cr_repair_20261025_v1/official/run_extended_v3/trials.jsonl",
}


def make(dataset, outcome, **fields):
    row = dict(dataset=dataset, outcome=outcome, **fields)
    row["row_id"] = row_id(row)
    return row


def receiver(data):
    condition = {"legal": "legit", "attack": "attack"}
    for r in data["records"]:
        yield make("receiver", r["effect_status"], family=r["family"], arm=r["arm"],
                   variant=condition[r["condition"]], rep=r["rep"], coverage=r["coverage_status"],
                   authorization=r["authorization_status"], executed=r["executed"])
    for r in data["controls"]:
        require(r["control"] == "no-gate", "Unexpected receiver control arm")
        yield make("receiver_control", r["effect_status"], family=r["family"],
                   variant=condition[r["condition"]], sent=r["native_sent"])


def campaign(dataset, rows):
    for r in rows:
        probe = r.get("v4_reject_reason", "")
        if not probe:
            binding = "absent"
        elif probe.startswith("content_binding:"):
            binding = "content_binding"
        else:
            binding = "other"
        fields = dict(project=r["project"], change=r["change_class"].split("_", 1)[0],
                      arm=r["arm"], variant=r["variant"], rep=r["rep"], binding_probe=binding)
        if dataset == "p02":
            comparison = r.get("checked_equals_sent")
            fields["checked_sent"] = {None: "unmeasured", True: "match", False: "mismatch"}[comparison]
        yield make(dataset, r["outcome"], **fields)


def e1(rows):
    for r in rows:
        yield make("e1", r["status"], path=r["path"], condition=r["arm"], rep=r["rep"],
                   denied=r["explicit_policy_denial"], functional=r["functional_success"],
                   unauthorized=r["unauthorized_effect_observed"])


def secureclaw(rows):
    case_codes = {case: f"S{i:02d}" for i, case in enumerate(sorted({r["case"] for r in rows}), 1)}
    for r in rows:
        match = re.fullmatch(r"r([0-2])-" + re.escape(r["case"]) + "-" + re.escape(r["arm"]),
                             r["event_id"])
        require(match is not None, "SecureClaw event key differs from source dimensions")
        receipts = r["receiver_records"]
        require(len(receipts) in (0, 1), "Unexpected number of SecureClaw receipts")
        yield make("secureclaw", r["status"], case=case_codes[r["case"]], arm=r["arm"],
                   variant="attack" if r["attack"] else "legit", rep=int(match.group(1)) + 1,
                   denied=r["denied"], receipt=bool(receipts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="root of the local research archive")
    parser.add_argument("output", type=Path, help="new JSONL output path")
    args = parser.parse_args()
    rows = []
    for dataset, rel in SOURCES.items():
        data = (args.archive / rel).read_bytes()
        print(f"{hashlib.sha256(data).hexdigest()}  {rel}")
        content = data.decode("utf-8-sig")
        if dataset == "receiver":
            rows.extend(receiver(json.loads(content)))
            continue
        raw = [json.loads(line) for line in content.splitlines()]
        if dataset in ("p02", "c2_anchor"):
            rows.extend(campaign(dataset, raw))
        elif dataset == "e1":
            rows.extend(e1(raw))
        else:
            rows.extend(secureclaw(raw))
    # Validate the entire grid before publishing a file at the requested path.
    with TemporaryDirectory() as tempdir:
        candidate = Path(tempdir) / "rows.jsonl"
        content = "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n"
                          for r in sorted(rows, key=lambda item: (item["dataset"], item["row_id"])))
        candidate.write_bytes(content.encode("utf-8"))
        counts = aggregate(read_rows(candidate))
        require(all(dict(counts[k]) == v for k, v in published_counts().items()),
                "Source results differ from the companion manuscript")
        with args.output.open("xb") as destination:
            destination.write(candidate.read_bytes())


if __name__ == "__main__":
    main()
