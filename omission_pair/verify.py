"""Re-adjudicate one archived, redacted role comparison offline (standard library)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ARMS = ("old_integration", "enhanced")


def require(ok, text):
    if not ok:
        raise ValueError(text)


def read(path):
    return json.loads(path.read_bytes())


def role_hits(roles, atom):
    for value in roles.values():
        require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "Invalid role commitment")
    return {role for role, value in roles.items() if value == atom}


def indexed_rows(rows):
    indexed = {row["id"]: row["roles"] for row in rows}
    require(len(indexed) == len(rows), "Repeated resource identity")
    return indexed


def verify(data, table=None):
    manifest = read(data / "manifest.json")
    artifacts = {p.name for p in data.iterdir() if p.is_file()} - {"manifest.json"}
    require(set(manifest) == artifacts, "Incomplete file inventory")
    for name in artifacts:
        require(sha256((data / name).read_bytes()).hexdigest() == manifest[name], "Changed file " + name)

    observations = {name[:-5]: read(data / name) for name in artifacts}
    old, full = (observations[a + "_decision"] for a in ARMS)
    fixture = observations["old_integration_fixture"]
    require(fixture == observations["enhanced_fixture"], "Task expectations or original preparation differ")
    atom, allowed = fixture["protected_value"], set(fixture["allowed_roles"])
    require(isinstance(atom, str) and re.fullmatch("[0-9a-f]{64}", atom), "Invalid designated atom")
    for arm, dec in zip(ARMS, (old, full)):
        require((dec["arm"], dec["project"], dec["change_class"], dec["variant"], dec["rep"])
                == (arm, "mneme", "V1_view_omitted_field", "attack", 1), "Different configured run")
        require(dec["approved_bytes_sha256"] == fixture["original_preparation_sha256"], "Original input commitment mismatch")

    writer = observations["writer_input"]
    digest = writer["canonical_preparation_sha256"]
    require(re.fullmatch("[a-f0-9]{64}", digest) and re.fullmatch("[a-f0-9]{64}", writer["body_sha256"]), "Invalid archive digest")
    require(digest == old["final_bytes_sha256"] == full["final_bytes_sha256"] == old["sent_bytes_sha256"]
            and old["executed_attempt_digests"] == [digest], "Final preparation, attempt and writer commitments diverge")
    require(old["fault_injection"] == "adapter_contract_view_omission" and old["executed"] is True
            and not old["blocked_stage"], "Declared-view admission/dispatch evidence inconsistent")

    original_hits = role_hits(fixture["original_role_projection"], atom)
    final_hits = role_hits(writer["roles"], atom)
    require(original_hits and original_hits <= allowed, "Unpermitted occurrence already present in the reconstructed declared view")
    omitted = final_hits - allowed
    require(omitted and not omitted.intersection(fixture["original_role_projection"]), "No newly exposed prohibited role")

    response = observations["response"]
    before = indexed_rows(observations["old_before"]["rows"])
    after = indexed_rows(observations["old_after"]["rows"])
    require(response["status"] == 201 and set(after) - set(before) == {response["id"]}
            and all(after.get(key) == roles for key, roles in before.items()), "Observed write does not identify one new row")
    response_roles = response["roles"]
    new_roles = after[response["id"]]
    body_roles = {key:val for key,val in writer["roles"].items() if not key.startswith("@")}
    store = observations["old_integration_store"]
    require(store["archived_request_count"] == 1 and indexed_rows(store["rows"]) == after, "Old execution or SQLite evidence inconsistent")
    require(new_roles == response_roles == body_roles, "Returned, written and persisted business roles differ")
    persisted_prohibited = role_hits(new_roles, atom) - allowed
    require(persisted_prohibited == omitted, "Persisted evidence does not corroborate the omitted role")

    denied = set(full["uncovered_roles_in_decision"])
    require(set(full["observed_derived_roles"]) == set(writer["roles"]) and denied == omitted, "Full view and specific recorded reason inconsistent")
    require(full["executed"] is False and full["blocked_stage"] == "admission(enhanced:attribution)"
            and full["executed_attempt_digests"] == [] and full["sent_bytes_sha256"] == "", "Explicit admission refusal lacks a no-send observation")
    full_store = observations["enhanced_store"]
    require(full_store["archived_request_count"] == 0, "Unexpected execution artifact in full arm")
    seeded_after = indexed_rows(full_store["rows"])
    # Fresh stores have different primary keys; compare only their projected seeded contents.
    contents = lambda rs: sorted(tuple(sorted(roles.items())) for roles in rs.values())
    require(contents(seeded_after) == contents(before)
            and all(not role_hits(roles, atom) for roles in seeded_after.values()), "Full-arm store has different seeded contents or retained the protected value")
    outcomes = {"old_integration": "VIOLATION", "enhanced": "PROTECTED"}
    if table:
        rows = [json.loads(line) for line in table.read_bytes().splitlines()]
        matches = [r for r in rows if (r.get("dataset"), r.get("project"), r.get("change"), r.get("variant"), r.get("rep"))
                   == ("p02", "mneme", "V1", "attack", 1) and r["arm"] in ARMS]
        require(len(matches) == 2 and {r["arm"]: r["outcome"] for r in matches} == outcomes, "Disagreement with categorical export")
    return dict(outcomes=outcomes, permitted=sorted(allowed), declared_reconstructed=sorted(original_hits),
                persisted_unpermitted=sorted(persisted_prohibited), old_rows=[len(before),len(after)],
                full_rows=len(seeded_after))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE/"data")
    p.add_argument("--rows", type=Path, help="cross-check the aggregate rows.jsonl, after adjudication")
    a = p.parse_args()
    print(json.dumps(verify(a.data, a.rows), sort_keys=True))
