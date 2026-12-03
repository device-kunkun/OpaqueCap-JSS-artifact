# Checking release authorization after serialization

Unzip the complete electronic supplement. Use Python 3.10 or newer. From the directory containing this file, run `python -B verify_all.py`. The check uses the standard library and reads the supplied files offline.

| Manuscript result | Starting point | What the reader can check |
|---|---|---|
| Declared-view omission and matched control (Table 1) | [Categorical data and protocol](README.txt) | Recount 6/24 with the injected omission, 0/24 with the final view, and 48 matched outcomes. These records contain the original classification and grid coordinates. |
| One Table 1 omission, paired by task and repetition | [Static omission record](omission_pair/README.md) | Compare the task roles, committed values at the writer and receiver, the reconstructed declared view, and the final-view admission decision. |
| Eight compatible families (Table 2) and earlier interfaces (Appendix) | [Categorical records](rows.jsonl) | Recount legitimate completions, explicit decisions and observed effects within each study. |
| Fifteen ordinary upstream tasks (Table 3) | [Roster and reading rules](ADDITIONAL_README.txt) | Check all 60 cells, direct business feasibility and each arm's 1/13. |
| Two illustrated Table 3 tasks | [Worked cases](worked_cases/README.md) | Re-derive a supported write (M02) and a missed legitimate write (M01) from the application request, frozen fields, response bodies, writer observations and SQLite contents. |
| M01 diagnostic following Table 3 | [Metadata diagnostic](metadata_check/README.txt) | Reconstruct the four field subsets, trace their 16 runs and compare each pair with the other field held fixed. These are additional trials on a single request. |
| Twenty previously studied requests, new paired runs (Table 4) | [Evidence and rules](paired_upstream/README.md), [all twenty requests](paired_upstream/paired_requests.csv) | Compare both generations on the same native-confirmed tasks and examine the recorded cause of each missed write. |
| Supported-path timing (Table 5) | [Timing data dictionary](ADDITIONAL_README.txt) | Recompute block quantiles and paired differences from per-request timings. |

A run, a repetition of the same task, a selected upstream request and a service are different units. The two worked cases are already in the upstream cohort and are selected illustrations. The omission example re-examines two existing Table 1 rows. The metadata diagnostic and the twenty-input retrospective comparison have separate execution grids. The supplementary records document which claims can be adjudicated directly and which depend on a reconstructed view. The remaining exported rows support checks of grid completeness and counts. Live service reconstruction is a separate operation.

The illustrated Mneme test material is reproduced under its [MIT license](worked_cases/data/LICENSE-Mneme.txt). The paired replay package supplies the applicable upstream notices with its source fixtures. No network connection or running model is needed for the supplied checks.
