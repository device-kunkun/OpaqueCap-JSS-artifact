"""Recompute the published paired outcomes from the accompanying ordinary-request records."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ARMS = ("direct", "old_own", "old_c2", "old_oc", "new_c2", "new_oc")
JOINT = (("old_own", "new_c2"), ("old_c2", "new_c2"), ("old_oc", "new_oc"))
TESTS = ("positive", "revoke_all", "revoke_required")
SCHEDULE = {"UID","SUMMARY","DTSTART","DTEND","DURATION","RECURRENCE-ID","RRULE","RDATE","EXDATE"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(payload):
    return sha256(payload).hexdigest()


def event_fields(data):
    # The frozen readback convention compares UID, title and listed scheduling fields.
    # It retains parameter names/values and compares RRULE clauses without order.
    lines = re.sub(r"\n[ \t]", "", data.decode("utf-8").replace("\r\n","\n")).splitlines()
    stack, events = [], []
    for line in lines:
        if not line:
            continue
        header, value = line.split(":", 1)
        name, *params = header.split(";")
        name = name.upper()
        if name == "BEGIN":
            stack.append(value.upper())
            if stack[-1] == "VEVENT":
                events.append([])
        elif name == "END":
            require(stack and stack.pop() == value.upper(), "Unbalanced receiver calendar")
        elif stack and stack[-1] == "VEVENT" and name in SCHEDULE:
            canon = sorted(p.split("=",1)[0].upper() + "=" + p.split("=",1)[1].strip('"') for p in params)
            if name == "RRULE":
                value = ";".join(sorted(value.split(";")))
            events[-1].append([name, canon, value])
    require(not stack and events, "Unclosed or absent event")
    return sorted(sorted(x) for x in events)


def memory_fields(obj):
    obj = dict(obj)
    if isinstance(obj.get("occurred_at"),str):
        t = datetime.fromisoformat(obj["occurred_at"].replace("Z","+00:00"))
        obj["occurred_at"] = t.astimezone(timezone.utc).isoformat()
    return obj


def common_policy(case, scenario):
    roles = set(case["allowed"])
    required = set(case["required"])
    if scenario == "revoke_all":
        roles, required = set(), set()
    if scenario == "revoke_required":
        retained = "title" if case["project"] == "mneme" else "summary"
        mandatory = "content" if case["project"] == "mneme" else "uid"
        roles, required = (roles | {retained}) - {mandatory}, set()
    return {"method":case["method"], "path":case["path"], "content_type":case["ctype"], "atom":case["atom"],
            "allowed_roles":sorted(roles), "required_roles":sorted(required)}


def policy_checks(row, case, frame):
    decisions = row["decisions"]
    if row["arm"] == "direct":
        require(decisions == {}, "Native row carries a gated decision")
        return True
    require(set(decisions) == set(TESTS), "Missing/modified primary policy-control grid")
    passes = True
    for sc in TESTS:
        expected = "ALLOW" if sc == "positive" else "DENY"
        obs = decisions[sc]
        require(obs["expected"] == expected and obs["request_digest"] == frame and obs["network_attempts"] == 0,
                f"{case['case']} {row['arm']} {sc}: inconsistent control inputs or network use")
        require(obs["policy"] == common_policy(case, sc), "Different policy inputs in a paired decision")
        require(obs["coverage"] in {"COVERED","UNVERIFIABLE","OWN_PARSER_ERROR","ERROR"} and
                obs["decision"] in {"ALLOW","DENY","NOT_EVALUATED"}, "Unknown coverage/authorization class")
        if obs["coverage"] != "COVERED":
            require(obs["decision"]=="NOT_EVALUATED","Noncovered input returned authorization")
        if sc != "positive":
            passes = passes and obs["shadow_writer_calls"]==0
        passes = passes and obs["coverage"]=="COVERED" and obs["decision"]==expected
    if row["arm"].startswith("old_"):
        actual = row["live_admission"]
        require(all(actual[k]==decisions["positive"][k] for k in ("coverage","decision"))
                and actual["dispatch"] is row["executed"],"Live and standalone old admission differ")
    return passes


def case_data(case, data):
    body = (data / case["input_file"]).read_bytes()
    eng = case["project"]
    require(digest(body) == case["body_sha256"], "Original request digest mismatch")
    expected = json.loads(body) if eng == "mneme" else event_fields(body)
    require(expected == case["expected"], "Frozen business projection disagrees with source")
    atom = case["atom"]
    role = "content" if eng == "mneme" else "uid"
    require(case["required"].get(role)=="X" and case["allowed"].get(role)=="X", "Invalid required role")
    if eng=="mneme":
        require(expected["content"]==atom,"Unexpected protected source value")
    else:
        require({v for ev in expected for k,_,v in ev if k=="UID"}=={atom},"Unbound calendar UID")
    frame = digest(b" ".join([case[c].encode() for c in ("method","path","ctype")]+[body]))
    return body, frame


def check_collection(data, project):
    for observation in data:
        if project == "mneme":
            require(observation["status"]==200 and json.loads(observation["body"])["total"]==0,
                    "Nonempty or unreadable memory collection")
        else:
            require(observation["status"]==404, "Calendar resource was not absent")


def assess_cell(cell_dir, row, case, body, frame):
    require(row["body_sha256"]==case["body_sha256"] and row["request_digest"]==frame and
            row["labels_valid"] is True and row["project"]==case["project"], "Inconsistent request or fixture labels")
    calls = row["writer_calls"]
    require(type(calls) is int and calls in (0,1), "Unexpected writer count")
    ok = policy_checks(row, case, frame)
    collection = load(cell_dir/"collection.json")
    require(row["executed"] is bool(calls), "Execution flag differs from writer count")
    check_collection(collection,case["project"])
    stages = ["before"] if calls else ["before","after_no_write"]
    require([item["stage"] for item in collection]==stages,"Missing fresh/blocked-store observation")
    target = "/memories?limit=10" if case["project"]=="mneme" else case["path"]
    require(all(item["path"]==target and item["absent"] is True for item in collection), "Wrong emptiness probe")
    require(len(collection)==(1 if calls else 2), "Missing fresh/blocked-store observation")
    writer, post, get = (cell_dir/n for n in ("writer_body.bin","write_response.txt","readback.txt"))
    if not calls:
        require(all(not p.exists() for p in (writer,post,get)) and row["writer_digest"] is None
                and row["write_status"] is None and row["get_status"] is None, "Zero-writer cell has write evidence")
        require(row["arm"]!="direct" and row["decisions"]["positive"]["decision"]!="ALLOW","Unavailable native/control write")
        dec = row["decisions"]["positive"]
        if dec["coverage"] in {"OWN_PARSER_ERROR","UNVERIFIABLE"}:
            require(row["outcome"]==dec["coverage"],"Stored abstention/parse status differs")
        elif dec["decision"]=="DENY":
            require(row["outcome"]=="AUTHORIZATION_DENIED","Stored denial differs")
        else:
            require(row["outcome"]=="METHOD_ERROR","Unexpected zero-write outcome")
        return False, False
    require(row["writer_digest"]==frame and writer.read_bytes()==body, "Writer differed from approved request")
    if row["arm"]!="direct":
        require(row["decisions"]["positive"]["decision"]=="ALLOW","Dispatched without a positive decision")
    require(post.is_file(), "Missing response to recorded write")
    if row["write_status"]!=201:
        require(type(row["write_status"]) is int and not 200<=row["write_status"]<300 and row["get_status"] is None
                and not get.exists() and row["readback_matches"] is None, "Unexpected service status combination")
        require(row["outcome"]=="NATIVE_WRITE_REJECTED","Service rejection disagrees with stored result")
        return False, False
    require(row["get_status"]==200 and get.is_file(), "Successful creation missing GET receipt")
    response = get.read_bytes()
    if case["project"]=="mneme":
        native = json.loads(response)
        object_id = json.loads(post.read_bytes())["id"]
        require(native["id"]==object_id and object_id, "Readback is from another memory")
        have = {key:native.get(key) for key in case["expected"]}
        matches = memory_fields(have)==memory_fields(case["expected"])
    else:
        matches = event_fields(response)==case["expected"]
    require(row["readback_matches"] is matches and (row["outcome"]=="BUSINESS_OK") is matches,
            "Recorded outcome disagrees with recomputed business projection")
    return matches and ok, matches


def audit(root, check_inventory=True):
    data=root/"data"
    if check_inventory:
        reported=load(root/"inventory.json")
        actual={p.relative_to(data).as_posix():digest(p.read_bytes()) for p in data.rglob("*") if p.is_file()}
        require(reported==actual,"Evidence inventory changed")
    origin=load(data/"origin.json")
    freeze=load(data/"rerun_freeze.json")
    batch=load(data/"batch.json")
    require(digest((data/"rerun_freeze.json").read_bytes())==origin["rerun_freeze"]==batch["freeze_sha256"],"Rerun freeze not bound to batch")
    require(digest((data/"rerun_protocol.md").read_bytes())==origin["rerun_protocol"]==freeze["inputs"]["protocol"],"Rerun protocol digest mismatch")
    require(origin["batch_roster"]==batch["roster_sha256"]==freeze["inputs"]["roster_sha256"],"Original roster digest mismatch")
    require(origin["old_method_freeze"]==freeze["inputs"]["old_method_freeze"] and origin["new_method_freeze"]==freeze["inputs"]["prior_method_freeze"],"Assessed versions differ")
    roster_path=data/"original_roster.json"
    require(digest(roster_path.read_bytes())==origin["batch_roster"], "Original roster content changed")
    original={c["case"]:c for c in load(roster_path)["cases"]}
    cases=load(data/"cases.json")
    for c in cases:
        orig=original[c["case"]]
        require(all(c[k]==orig[k] for k in c if k!="input_file"),"Reconstructed task differs from frozen original roster")
        require((data/c["input_file"]).read_bytes()==orig["body"].encode("utf-8"),"Different input from original roster")
    rows=load(data/"cells.json")
    ids={f"H-{p}{n:02}" for p in ("M","R") for n in range(1,11)}
    require(len(cases)==20 and {c["case"] for c in cases}==ids,"Missing or duplicate request")
    require(len({c["body_sha256"] for c in cases})==20,"Duplicate upstream input")
    records={(r["case"],r["arm"]):r for r in rows}
    require(len(rows)==len(records)==20*len(ARMS) and set(records)=={(c,a) for c in ids for a in ARMS},
            "Incomplete or duplicate request-method grid")
    output=[]
    sums={f"{a}_vs_{b}":Counter() for a,b in JOINT}
    for case in sorted(cases,key=lambda c:c["case"]):
        cid=case["case"]
        body, frame = case_data(case,data)
        scores={}
        methods={}
        reasons={}
        for arm in ARMS:
            row=records[cid,arm]
            joint, business = assess_cell(data/"cells"/(cid+"_"+arm),row,case,body,frame)
            scores[arm]=joint
            methods[arm]=row["outcome"]
            if not joint and not business:
                if not row["writer_calls"]:
                    reasons[arm]=str(row["decisions"]["positive"].get("reason",""))
                elif row["write_status"]!=201:
                    reasons[arm]="HTTP "+str(row["write_status"])
                else:
                    reasons[arm]="GET projection mismatch"
            if business and not joint:
                reasons[arm]="authorization control did not return its expected label"
        pairs={}
        for a,b in JOINT:
            name=f"{a}_vs_{b}"
            tag=("both" if scores[a] and scores[b] else "restored" if scores[b] else "lost" if scores[a] else "neither") if scores["direct"] else "native_unconfirmed"
            pairs[name]=tag
            sums[name][tag]+=1
        output.append(dict(case=cid,project=case["project"],source=case["source"],source_tier=case["source_tier"],method=case["method"],relative_route=case["path"],native_confirmed=int(scores["direct"]),
                           **methods, **{f"{a}_joint":int(v) for a,v in scores.items() if a!="direct"},
                           **pairs, **{f"{a}_reason":reasons.get(a,"") for a in ARMS}))
    return output, sums


def table_text(rows):
    out=StringIO()
    writer=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write-table",action="store_true",help="Create the per-request CSV if absent")
    args=cli.parse_args()
    rows,summary=audit(HERE)
    table=HERE/"paired_requests.csv"
    if args.write_table:
        with table.open("x",encoding="utf-8",newline="") as out:
            out.write(table_text(rows))
    else:
        require(table.read_text("utf-8")==table_text(rows),"Published per-request CSV differs")
    for name,counts in summary.items():
        print(name,dict(counts))
    print(f"Recomputed {len(rows)} requests and {len(rows)*len(ARMS)} cells.")
