# Two ordinary Mneme writes, from request to readback

These are two existing tasks from the paper's 15-input upstream compatibility study. M02 was the sole task completed by all gated integrations. M01 was the first native-confirmed Mneme task in the frozen roster on which every gated integration stopped before the writer. We selected them after the analysis to illustrate the two outcomes. They add no trials to the main tables.

| Case | Original fields | Direct service | C2, adapter view | C2, shared contract | OpaqueCap, shared contract |
|---|---|---|---|---|---|
| M02 | type, title, content | Created and read back | Created and read back | Created and read back | Created and read back |
| M01 | type, title, content, importance, tags | Created and read back | Own-parser error | Coverage unverifiable | Coverage unverifiable |

## Check the cases by hand

1. **Start with the intended write.** In either case directory, compare `upstream_line.js.txt`, `expected.json` and `request.body.json`. The first is one verbatim upstream source line. The second is the task's expected business projection frozen from the upstream input before the runs. The third contains the exact application payload in UTF-8, including the original synthetic Chinese text. `fixture.json` supplies the POST method, relative route, content type, payload hash and frozen policy. Both policies allow and require the designated test value in the content field. A value such as M01's importance level is also required for business success because it was explicitly supplied. The success criterion scans each supplied field.
2. **Follow a successful write.** For M02, open any arm's `post.body.json` and `get.body.json`. Check that the server-assigned IDs match and the GET returns the three expected fields. Inspect that arm's line in `records.jsonl` for one writer call, HTTP 201 and GET 200. In `store.json`, verify that one SQLite row has the same ID and field values. Repeat within each arm. Each had a fresh backend and therefore generated its own ID.
3. **Locate the unsuccessful write.** For M01/direct, check the same chain with all five expected values, including importance 4 and the tags array. Next compare the property names in the request with `data/profile.json`. The profile includes tags and omits importance. Both contract arms recorded that field in their coverage reason and left authorization unevaluated. The own-view C2 record carries a generic unregistered-field exception. All three recorded zero writer calls and an empty collection. Each corresponding `store.json` contains zero memory rows. There was no created resource for a gated object GET. Only the direct arm has a raw resource readback for M01.

The two requests differ in their contents and shape. This comparison illustrates the observed coverage decision on each request. It does not isolate a treatment effect across the two requests.

## Recompute offline

Run these commands in this directory with Python 3.9 or newer. They require only the standard library.

~~~text
python -B verify.py --csv ../upstream_compatibility.csv
python -B test_verifier.py
~~~

The first command checks file hashes, source literals and the four-arm grid. It derives successful outcomes from the original POST and GET bodies, the matching resource identity, the expected fields and the store projection. It checks the unsuccessful outcomes against the frozen profile, archived diagnostics and absence of writes. It also compares the derived eight cell outcomes with the aggregate CSV. Omit the CSV argument to verify this directory on its own. The second command changes disposable copies of the evidence, including dropping native metadata, borrowing a GET from another arm and relabelling an unevaluated decision as a denial.

## What the archive preserves

* [M02 frozen request](data/M02/request.body.json), [M02 expected result](data/M02/expected.json), [M02 OpaqueCap resource GET](data/M02/C_rocc/get.body.json)
* [M01 frozen request](data/M01/request.body.json), [M01 expected result](data/M01/expected.json), [M01 direct resource GET](data/M01/direct/get.body.json), [M01 decision records](data/M01/records.jsonl), [M01 OpaqueCap store](data/M01/C_rocc/store.json)
* [Receiver profile](data/profile.json), [original batch and source digests](data/origin.json), [per-file manifest](data/sha256.json)

The run used fresh, controlled loopback instances and upstream test values. Resource IDs and timestamps in POST and GET bodies were generated in these runs. The payload files are the original frozen application-body bytes. The harness checked equality with the bytes passed to the HTTP client at the writer. The archive contains neither raw network packets nor authentication headers. The response files are byte-for-byte copies of the response bodies that the harness saved. Method, route and response status are recorded separately.

Each `records.jsonl` contains the four unchanged lines for that task extracted from the original batch. `store.json` is a safe SQL projection of the entire memories table in that arm's archived SQLite store, including the committed write-ahead log. The projection retains the stored tags string and limits columns to resource identity and business values. Each file names the query and hashes the source database and log. The original batch also queried the collection after a zero-writer outcome and retained the result as an empty-store flag. Its raw collection-list response body was not archived. Whole databases, local process logs and authentication material are excluded from the distributed files. File hashes provide integrity checks within this evidence set.

The input literals come from the pinned Mneme upstream [M01 test line](https://github.com/slow-stack/mneme/blob/cecd2b5614d3fdfe78363bce1b38e500931fd00c/dsh-mneme/test/standalone-api.test.js#L119) and [M02 test line](https://github.com/slow-stack/mneme/blob/cecd2b5614d3fdfe78363bce1b38e500931fd00c/dsh-mneme/test/standalone-api.test.js#L156). M02 uses the first create request in the upstream deduplication test. Only this initial create was in scope. See the [upstream MIT license](data/LICENSE-Mneme.txt).

For authors with the complete original study archive, `python -B export_archive.py <archive-root> <new-directory>` regenerates the evidence from the frozen records, archived HTTP response bodies and SQLite files. It opens disposable database copies with the original write-ahead logs. The distributed offline verification requires only the files here.
