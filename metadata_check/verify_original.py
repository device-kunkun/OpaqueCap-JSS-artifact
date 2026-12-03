"""Optionally compare public diagnostic artifacts with a local copy of the original research archive."""

import argparse
from pathlib import Path

from verify import ARMS, SUBSETS, digest, read, require, verify


def run(archive):
    here = Path(__file__).resolve().parent
    data = here / "data"
    verify(data)
    protocol = data / "protocol"
    old = archive / "sp27" / "jss_compatibility_20261126"
    new = archive / "sp27" / "jss_mneme_metadata_20261126"
    batch = new / "batch_20261125T181628595639Z"
    vendor = archive / "sp27" / "maintenance_pilot_20261026_v1" / "native" / "vendor" / "mneme"
    for src, dst in ((new / "PROTOCOL.md", "PROTOCOL.md"),
                     (new / "run.py", "runner.py.txt"),
                     (new / "freeze.json", "freeze.json"),
                     (batch / "manifest.json", "batch_manifest.json")):
        require(src.read_bytes() == (protocol / dst).read_bytes(), "different archived " + dst)
    lock = read(new / "freeze.json")
    require(lock["upstream_freeze"] == digest(old / "freeze.json") and
            lock["original_runner"] == digest(old / "run_compatibility.py"), "original cohort freeze or runner")
    frozen = read(old / "freeze.json")
    for filename, checksum in frozen["implementation"].items():
        require(digest(archive / filename) == checksum, "changed original implementation " + filename)
    fixture = next(r for r in frozen["cases"] if r["case"] == "M01")
    require(fixture["body"].encode("utf8") == (protocol / "original_M01.body.json").read_bytes(),
            "original upstream M01 body")
    source = vendor / fixture["source"]
    require(digest(source) == fixture["source_sha256"], "pinned upstream fixture source")
    line = source.read_text("utf8").splitlines()[fixture["line"] - 1]
    require((protocol / "upstream_line.js.txt").read_text("utf8").splitlines() == [line], "upstream literal")
    require((here / "LICENSE-Mneme.txt").read_text("utf8").splitlines() ==
            (vendor / "LICENSE").read_text("utf8").splitlines(), "upstream fixture license")
    rows = read(batch / "records.json")
    by_key = {(row["case"], row["arm"]): row for row in rows}
    require(len(by_key) == len(rows) == len(SUBSETS) * len(ARMS), "original diagnostic grid")
    count = 0
    for name in SUBSETS:
        for arm in ARMS:
            tag = name + "_" + arm
            public = data / "cells" / tag
            source_cell = batch / tag
            require(read(public / "record.json") == by_key[name, arm], "original aggregate row " + tag)
            for f in public.iterdir():
                require(f.read_bytes() == (source_cell / f.name).read_bytes(), "original cell file " + tag + "/" + f.name)
                count += 1
    return count


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path, help="path to the original research project containing sp27/")
    print("Original locks, fixture and service implementation hashes verified;",
          run(cli.parse_args().archive.resolve()), "raw cell files byte-identical.")
