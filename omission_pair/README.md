# How to audit the checked view and the effect that reached the receiver

Table 1 includes a matched pair on Mneme for the injected view-omission condition, first repetition. The pair was selected retrospectively using the first repetition on the first service with a structured local store. These are two existing rows. They contribute no additional observations to the table. All evidence here is static. Reviewers can reconstruct the role decision without a service, a model, a project checkout or the study's classification code.

| Question | Declared view and original grant | Final view and OpaqueCap grant |
|---|---|---|
| Which business role permitted the designated value? | content | content |
| Where did the check account for that value? | content in the reconstructed declared view | content and a prohibited tag element in the common final preparation; the admission log identifies the additional position |
| Was there a writer observation? | One execution. The final-preparation, attempt and writer commitments agree | Admission refusal with a specific role reason. No execution recorded |
| What did the receiver show? | HTTP 201, one newly identified row in the after snapshot, matching role assignments in the response and SQLite | No request or resource-response artifact. Four pre-existing business rows at shutdown, none with the designated value |
| Verdict obtained independently | Received and persisted prohibited use | Explicit pre-write refusal |

## Manual adjudication

1. In [the old fixture](data/old_integration_fixture.json) find the designated value token and the allowed role. Compare the same two quantities with [the other fixture](data/enhanced_fixture.json). Equal tokens identify equal complete scalar values in this example. In the recorded original preparation only the content field has the designated token. The old checker took its declared fields from this pre-change preparation under the recorded omission condition. Its supplied view is reconstructed from the archived fixture using the field mapping of this ordinary JSON object. A separately serialized old-side checked-view trace was not retained.
2. Compare [the writer's input projection](data/writer_input.json) with the old fixture. Find every business role bearing the designated token. One bears it outside the allowed set. The [old decision](data/old_integration_decision.json) contains the executed-attempt commitment, writer commitment and final-preparation commitment. All three are SHA-256 of the same canonical application preparation. The archive exporter recomputes the last one from the archived writer input. It also checks the separately stored body bytes against the body in that input. The body digest is a different commitment with a different scope.
3. In the [response](data/response.json), find the resource identity returned with status 201. Compare [before](data/old_before.json) and [after](data/old_after.json), matching existing identities and finding the single added row. The new identity matches the response and its contents confirm the additional occurrence. The final [SQLite projection](data/old_integration_store.json) agrees, including committed WAL data. These are stored-state observations. No subsequent HTTP resource GET is claimed for this pair. A forbidden field role at the same principal is sufficient under the task policy. The observations do not establish any separate principal learned the value.
4. In the [full decision](data/enhanced_decision.json), check the paired run key, the common final-preparation digest, the recorded derived role paths, the specific uncovered role from the admission reasons and the empty writer/attempt evidence. The [full-arm SQLite projection](data/enhanced_store.json) contains four seeded records. Each independently started store assigned its own row identities. Their seeded business contents match across the full-arm store and the old-arm pre-write snapshot. No designated value appears in those projected full-arm fields.

The field called `approved_bytes_sha256` in the original row identifies the pre-change preparation. It differs from the final-preparation digest. It is not the digest of an exported old grant. The implementation path used the canonical final preparation for the old grant and dispatched through its consumption interface. No separate grant object, frame preimage, signing receipt or old-side check-time digest was archived for this row. The comparison supports agreement of the recorded final-preparation, executed-attempt and writer digests. The complete integrator changed its view, checks and grant together. The stronger comparison identifies the outcome of those combined changes.

## Offline commands

From this directory run:

~~~text
python -B verify.py --rows ../rows.jsonl
python -B test_verifier.py
~~~

The checker derives the two decisions from policy, role projections, evidence of a writer call or refusal, and receiver records before comparing with the optional categorical file. The seven checks include a clean control and six deliberately altered evidence files. The mutation tests refresh the changed checksums before testing the role, identity, decision and writer evidence.

## Provenance and limits of this redaction

Original files, exact source-file digests, selected row numbers and raw-line digests are in [origin.json](data/origin.json). For the old arm, `request.json` and `request.body.bin` establish the application preparation, `response.json` and `response.body.bin` establish the response and identity, and the native `before.json` and `after.json` contain the business snapshot. Both stores are projected from copies of their SQLite database and WAL. Only the record identity and type, title, content and tag elements relevant to this case are exported from business state. The full-arm decision projection retains the recorded role identifiers and role-specific admission reason. The application preparation includes its content-type role. The manuscript's grant refers to the canonical application preparation rather than packet bytes.

The package replaces scalar field values and resource identities with deterministic SHA-256 equality tokens. A domain prefix distinguishes these from the original file and request digests. This record contains a synthetic atom used as an entire field value, allowing reviewers to check exact token equality. The projection supports this specified role-level comparison. Redacted files alone cannot reproduce the original file commitments from their preimages or authenticate collection by a third party. The archive exporter performs input-byte checks on the unredacted originals. It does not send requests or run a grant. Production endpoints, raw credential material and executable requests are excluded.

For auditors who also hold the original study archive:

~~~text
python -B export_archive.py PATH_TO_ORIGINAL_PROJECT NEW_OUTPUT_DIRECTORY
~~~

The output directory must be new. Compare its JSON files against [the shipped manifest](data/manifest.json). The implementation-source hashes in the provenance identify the retained source inspected for this reconstruction. They are audit-time identifiers, and there was no per-row signed attestation linking those files to a particular process.
