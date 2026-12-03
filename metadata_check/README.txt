Metadata sensitivity of one ordinary Mneme create

Run from this directory with Python 3.8 or later. The audit uses the standard library and requires no service, network or project checkout.

    python -B verify.py
    python -B test_verifier.py

The first command independently checks the archived grid and prints each observed outcome. The second checks the original data plus six modified working copies, including changes to the optional field, the GET result, the newly created identity, the authorized content's location, the final empty collection and a cached decision label. The mutations refresh the relevant file checksum so that the tests exercise semantic consistency.

Question and design

The 15-example upstream cohort included M01, a positive Mneme create containing both tags and importance. Its direct write completed. The three checked integrations all stopped before their writers. To separate the two optional fields within this example, we retained neither, tags alone, importance alone, or both. Every retained field kept its original value, field order was preserved, and the content, method, relative route, rule and profiles stayed fixed. For each subset the direct, own-view C2 (A_rc2), contract C2 (B_rc2c) and contract OpaqueCap (C_rocc) configurations ran once, each on its own fresh local store. The experiment was specified after observing the cohort and frozen before running the 16 cells. It counts as a single-request diagnostic. The original cohort remains 15.

Working from the evidence

1. Compare data/protocol/upstream_line.js.txt and original_M01.body.json to data/requests/*.body.json. The full input reproduces the archived M01 body's SHA-256, 5442f938fe68a328f78f8e7615dfe5a9afb1c8e8777f6f6dc5fb956b36c6d746. Each other body is an exact UTF-8 serialization of the original field subset. The verifier checks the separate upstream literal and the allowed and required location of the designated content value.

2. Inspect data/cells/<subset>_<arm>/record.json for the request digest, writer count, decision and HTTP status. For each completed write, write_response.txt and readback.txt contain the archived HTTP response bodies. The audit checks creation and GET status, binds both responses to the same new ID, compares every supplied field and searches for the designated content in additional roles. Generated defaults are outside the input projection.

3. Every cell has collection.json with a pre-execution GET response. For cells with zero writer calls, it contains a second GET. Both responses must have status 200 and an empty collection, and there must be no resource POST or GET body for that cell. With that evidence, the own-view parser exception and the contract coverage decisions distinguish a parser error from an explicit inability to evaluate the request. Neither counts as a security denial.

4. The verifier derives a result for every cell from these observations before comparing it to the archived outcome label. The four direct controls all completed. The three gated integrations completed core and tags. With importance only or both optional fields present, own-view C2 reported a parser error and the two contract integrations reported unverifiable coverage. A difference attributable to inclusion of importance is observed with either setting of tags on this input. Each exact context was measured once.

Provenance and limits

The source literal is from slow-stack/mneme at revision cecd2b5614d3fdfe78363bce1b38e500931fd00c, dsh-mneme/test/standalone-api.test.js line 119. LICENSE-Mneme.txt accompanies the fixture. The hosted source link is https://github.com/slow-stack/mneme/blob/cecd2b5614d3fdfe78363bce1b38e500931fd00c/dsh-mneme/test/standalone-api.test.js#L119 .

The original upstream cohort batch is batch_20261125T165114964684Z. The diagnostic batch is batch_20261125T181628595639Z. Protocol/runner fingerprints are in data/protocol/freeze.json. The raw freeze, batch manifest, protocol and diagnostic runner text are preserved. The export checked the hashes of the original compatibility runner, original cohort freeze and registered implementation files against the source archive. The offline verifier compares the recorded original runner and freeze fingerprints to original_cohort_origin.json and checks the included diagnostic files directly. The original service checkouts and full original compatibility runner are outside this small bundle.

The request bodies are reconstructed byte-for-byte from the frozen inputs and matched to the per-cell recorded request digests. For sent cells the archived writer required exact body equality before making the HTTP call. The POST and GET bodies are copies of the receiver artifacts. Statuses and invocation counts come from the archived client instrumentation. The collection entries are its status and UTF-8 response-body observations. This package does not include a packet capture. The per-file SHA-256 inventory detects subsequent changes relative to this release. Rechecking archived responses is distinct from independently observing the live acquisition. No credentials or service configuration are needed for the offline audit.

Archive holders can additionally run the following command. It checks the source file and its fixture line, original freeze and registered implementations, practical acquisition protocol and runner, the consolidated grid, and all 52 public cell files against their original bytes.

    python -B verify_original.py PATH_TO_ORIGINAL_PROJECT
