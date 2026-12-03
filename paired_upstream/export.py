"""Export ordinary-request observations from an existing archived batch without starting a service."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tarfile


def digest(payload):
    return sha256(payload).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write("\n")


def export(batch, output):
    study = batch.parent.parent if batch.parent.name == "batches" else batch.parent
    sp27 = study.parent
    public = output / "data"
    public.mkdir(parents=True, exist_ok=False)
    src = sp27 / "policy_scope_pilot_20261126/holdout/roster_audited.json"
    if (batch / "roster.json").read_bytes() != src.read_bytes():
        raise ValueError("Retrospective batch used a different roster")
    roster = load(src)
    by_id = {c["case"]: c for c in roster["cases"]}
    input_dir = public / "inputs"
    input_dir.mkdir()
    cases = []
    for c in roster["cases"]:
        name = c["case"] + (".json" if c["project"] == "mneme" else ".ics")
        b = c["body"].encode()
        if digest(b) != c["body_sha256"]:
            raise ValueError("Changed original body: " + c["case"])
        (input_dir / name).write_bytes(b)
        selected = {k:c[k] for k in ("case","project","source","source_sha256","source_tier","line","same_structure_dev","structure_digest","expected","atom","allowed","required","method","path","ctype","body_sha256")}
        selected["input_file"] = "inputs/" + name
        cases.append(selected)
    write(public/"cases.json", cases)
    shutil.copyfile(src,public/"original_roster.json")
    rows=[]
    cells = public / "cells"
    cells.mkdir()
    lines = (batch / "records.jsonl").read_bytes().splitlines()
    for line in lines:
        raw = json.loads(line)
        cid, arm = raw["case"], raw["arm"]
        if cid not in by_id or not arm.replace("_","").isalnum():
            raise ValueError("Unexpected case or arm")
        row = {k:raw[k] for k in ("case","project","arm","request_digest","body_sha256","labels_valid","writer_calls","writer_digest","write_status","get_status","readback_matches","decisions","outcome","executed")}
        row["original_line_sha256"]=digest(line)
        row["decisions"] = {key:{k:v for k,v in decision.items() if k in ("coverage","decision","reason","policy","expected","request_digest","network_attempts","shadow_writer_calls")} for key,decision in raw["decisions"].items()}
        if "live_admission" in raw:
            row["live_admission"] = {k:raw["live_admission"][k] for k in ("coverage","decision","dispatch")}
        rows.append(row)
        original = batch / (cid+"_"+arm)
        cell = cells / original.name
        cell.mkdir()
        for filename in ("writer_body.bin","write_response.txt","readback.txt","collection.json"):
            f=original/filename
            if f.is_file():
                shutil.copyfile(f, cell/filename)
    write(public/"cells.json",rows)
    frozen = study / "FREEZE.json"
    if not frozen.exists():
        frozen = study/"freeze.json"
    prot = study/"PROTOCOL.md"
    source_info = {x:digest(p.read_bytes()) for x,p in {"batch_records":batch/"records.jsonl","batch_roster":src,"old_method_freeze":sp27/"jss_compatibility_20261126/freeze.json","new_method_freeze":sp27/"policy_scope_pilot_20261126/FREEZE.json","rerun_freeze":frozen,"rerun_protocol":prot}.items()}
    source_info.update(batch=batch.name, mneme_commit=roster["mneme_revision"],radicale_commit=roster["radicale_revision"])
    shutil.copyfile(prot, public/"rerun_protocol.md")
    shutil.copyfile(frozen, public/"rerun_freeze.json")
    shutil.copyfile(batch/"batch.json", public/"batch.json")
    write(public/"origin.json",source_info)
    shutil.copyfile(Path(__file__).resolve().parents[1]/"worked_cases/data/LICENSE-Mneme.txt",output/"LICENSE-Mneme.txt")
    with tarfile.open(sp27/"jss_compatibility_20261126/radicale-source.tar.gz") as t:
        f=t.extractfile("Radicale-"+roster["radicale_revision"]+"/COPYING.md")
        (output/"LICENSE-Radicale.md").write_bytes(f.read())
    sums={p.relative_to(public).as_posix():digest(p.read_bytes()) for p in sorted(public.rglob("*")) if p.is_file()}
    write(output/"inventory.json",sums)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    export(args.batch.resolve(),args.output.resolve())
