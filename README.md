# Checking Release Authorization After Serialization in Agent Tool Adapters

## Verify the archived results

Extract the entire ZIP into an empty directory. Open a terminal in the extracted directory containing this README and run:

```sh
python -B verify_all.py
```

Use Python 3.10 or newer. On Windows, `py -3.12 -B verify_all.py` selects Python 3.12 explicitly. The ten checks use the Python standard library and local files. They require no package installation, GPU, model, credentials or running service. Success prints `All electronic supplement checks passed.` and exits with status 0. If a check fails, keep its output and check the extraction against SHA256SUMS.txt.

## What to inspect

| Question | Files | Expected observation |
|---|---|---|
| What happens when a checked view omits a field? | README.txt, rows.jsonl, omission_pair/ | Six violations in 24 prohibited runs with the injected omission, zero in 24 with the final view. The independent conventional control matches all 48 paired outcomes. The worked pair identifies the reconstructed parts of the earlier view. |
| Can an ordinary upstream write finish? | upstream_compatibility.csv, worked_cases/, metadata_check/ | In the initial cohort each narrow gate completes one of 13 native-confirmed tasks. Follow M02 for a completed write and M01 for an incomplete write. The M01 metadata diagnostic is a separate experiment. |
| Which tasks returned after expanding the configurations? | paired_upstream/ | Of 20 requests, 18 satisfy the native readback criterion. C2 and OpaqueCap each rise from 2/18 to 12/18. Mneme recovers eight writes and Radicale two. Six feasible calendar writes remain incomplete. |
| How are the remaining tables verified? | START_HERE.md, ADDITIONAL_README.txt, new_protocol.json, current_timing.csv | The table map points to the eight supported families, earlier interface comparisons and per-request measurements used to recompute block-level timing statistics. |

The worked examples revisit existing runs. Keep the 13-task and 18-task cohorts separate. For the selected cases the archive contains request and receiver evidence. For the remaining omission runs the exported categories support pairing and recounting. The command above audits archived evidence; reproducing the original live service executions requires the corresponding services, revisions and configurations.

## Contents, provenance and rights

This edition preserves the 441 evidence, documentation and program files of the original S1 archive (SHA-256 4e94f73a77e1144abaf648a8af2b80699dc929d887ba299c5900170bad985868). SHA256SUMS.txt covers all files except itself. The manuscript supplement and repository edition now use the same archive. See [LICENSE.md](LICENSE.md) for the MIT code license, CC BY 4.0 data and documentation license, and upstream exceptions.
