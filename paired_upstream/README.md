# Twenty upstream writes under frozen narrow and expanded integrations

This retrospective comparison reuses the entire 20-request roster from an earlier study. These cases and the expanded methods' prior outcomes were already known. The original article's separately selected 15 tasks keep their original denominator. An archived method, a versioned policy translation and the same task-level readback rules are applied to both versions on each of these 20 requests. The ordinary POST and PUT operations in the rerun used fresh local instances.

From this directory run:

    python -B verify.py
    python -B test_verifier.py

Both programs use the Python standard library and run offline. [Per-request outcomes](paired_requests.csv) lists all 20 inputs, whether native readback qualifies, the observed status and joint score of each integration, and the three paired classifications. Each pair compares the same request twice. The primary pairs are old contract C2 against expanded handwritten C2 and old contract OpaqueCap against expanded policy-compiled OpaqueCap. The own-view C2 comparison is secondary. The two primary pairs share cases, input features and components, so their counts cannot be added.

## Reconstructed outcomes

| Service | Direct tasks meeting the business criterion | Narrow contract C2 / OpaqueCap | Expanded C2 / OpaqueCap | Both / restored / lost / neither for each version pair |
|---|---:|---:|---:|---|
| Mneme | 10 of 10 | 2 / 2 | 10 / 10 | 2 / 8 / 0 / 0 |
| Radicale | 8 of 10 | 0 / 0 | 2 / 2 | 0 / 2 / 0 / 6 |
| Both services | 18 of 20 | 2 / 2 | 12 / 12 | 2 / 10 / 0 / 6 |

* **Completed in both versions** — H-M02 and H-M03.
* **Restored** — H-M01 and H-M04 through H-M09 included importance, and H-M10 included both importance and agent scope. The narrow contract's recorded reasons identify those unregistered keys. H-R01 and H-R06 first stopped at DURATION in the narrow contract. The expanded integrations completed each full request. First-reported parser reasons identify boundaries encountered and cannot single out a necessary change for every restored task.
* **Unfinished with both versions** — H-R02, H-R08 and H-R09 lack PRODID, H-R03 contains an unsupported nested reminder, H-R07 contains an unregistered Apple property, and H-R10 lacks the terminal CRLF expected by the expanded calendar parser. Each native write and projected GET succeeded. The [per-request table](paired_requests.csv) gives both old and new decisions, including earlier checks at which the narrow configuration stopped.
* **Outside the native-confirmed denominator** — H-R04's resource was created and returned with different date parameters, and H-R05's direct write returned 400. Both stay visible in the twenty-row table.

## Interpret the comparison

An upstream request enters the paired denominator when the direct arm writes the identical request once, the service creates the object, the GET succeeds, and the selected business fields match the frozen expectation. A gated success also requires an explicit positive authorization, two explicit denials on the original request under permission withdrawal, no writer or network activity under withdrawal, and exact positive delivery and readback. On all three old arms a positive decision can invoke a disposable writer inside the standalone shadow test; the archived live writer trace is separate. Coverage abstentions and parser errors receive no credit for explicit authorization. A case can have positive admission and an unsuccessful service write. Unconfirmed native cases remain in the table and outside the paired denominator.

All conditions shared the method, relative route, media type, request bytes, protected value, required/allowed roles and business projection for a given request. Fresh service instances use different loopback ports. The expanded pair shares both its interpreter and its delivery primitive. Its C2 role checks are handwritten; the OpaqueCap method selects checks from policy dependencies. The older pair uses its original profiles and grant implementations. This comparison tests those deployed configurations on the common primary intent. It does not separate the marginal effects of every change or compare execution speed, all expressive features of either policy language, or deployment frequency. Additional time-constrained checks from the earlier pilot lie outside this rerun.

## Trace one request

1. Open [the frozen input index](data/cases.json) to find a source commit/path reference, required and allowed roles, and expected business fields. Each field in this index and each body is cross-checked against the [unaltered original roster](data/original_roster.json), whose hash is bound to the [rerun freeze](data/rerun_freeze.json) and [batch](data/batch.json). Source paths and line numbers for qualifying Mneme cases, fixture names for Radicale, and earlier source hashes are recorded. The actual UTF-8 body is stored under `data/inputs`.
2. Check the case and arm in [cell observations](data/cells.json). Positive and withdrawn decisions record the supplied policy, result, reason, request binding and counted socket operations. For the old configurations the matching live admission is retained. The decisions, counts, and HTTP statuses are results of the archived local instrumentation.
3. A sent cell contains its actual writer bytes, write response body and any archived GET response. The verifier compares writer bytes and the framed method/path/content-type/body digest, checks statuses and compares the newly created and retrieved identity for Mneme. JSON compares all supplied fields. The calendar comparison unfolds lines and retains event UID, summary and specified time/recurrence properties and their parameters. It does not test every returned iCalendar property.
4. Every cell has the raw status and UTF-8 response content recorded by the fresh-store probe. A nonwrite has a second such probe after admission. An object GET does not exist if no object was written. A failed native or gated write can have a response without a subsequent object GET.
5. The verifier reconstructs results using these observations. It checks records against the release [file inventory](inventory.json) and printed [per-request CSV](paired_requests.csv). Mutation tests modify the actual readback, request-to-writer binding, policy input, network-use observation, empty-store evidence or cell grid and then exercise the semantic checks without using the inventory.

The archived application bodies are ordinary upstream test or documentation examples, reproduced under the upstream terms included here. Mneme input originates in [slow-stack/mneme](https://github.com/slow-stack/mneme/tree/cecd2b5614d3fdfe78363bce1b38e500931fd00c) ([license](LICENSE-Mneme.txt)); iCalendar fixtures originate in [Kozea/Radicale](https://github.com/Kozea/Radicale/tree/d2ca557a6270b6a3a510572372f794df27cb9b89/radicale/tests/static) ([COPYING](LICENSE-Radicale.md)). The original source archive hashes and normalized transaction body hashes are distinct. The evidence subset contains test content, receiver-generated IDs and timestamps. It omits authentication material, instance addresses, service logs and unrelated database contents. Raw writer files and HTTP response bodies are byte-for-byte copies of positive execution artifacts. Records and collection probes are application-level observations rather than packet captures. Digests attest consistency with the frozen recordings. They do not authenticate the act of collecting them.

Archive holders may run `python -B export.py PATH_TO_BATCH NEW_OUTPUT_DIRECTORY` to re-extract the files from the pinned research archive. No original research service, machine path or model is needed for `verify.py`.
