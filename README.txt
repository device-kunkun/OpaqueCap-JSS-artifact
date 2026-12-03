OpaqueCap. Categorical evidence for the view experiments and interface comparisons

Run this command from the extracted directory with Python 3.8 or later.

    python recount.py

The program uses the standard library, reads rows.jsonl beside the script and
prints each observed count. Exit code zero means the run keys cover the
specified experimental grids and the counts agree with the manuscript.
The program exits with an error for a missing or repeated cell or a difference
from the reported counts. To check another export, supply its path as the
first argument. The paper's results are frozen in published_counts(). Changes
to the input affect the independently computed counts in aggregate().

Data and units

rows.jsonl contains 754 records, one JSON object per line. Its SHA-256 is
aceb03964c30bf2e705a80eaf4da4fc0c1850bc1ca0cb7b22b93a6be8c3f48b8.
The row ID is a deterministic digest of the dataset and categorical grid
coordinates. All replicate indices in this file start at 1.

    receiver          144  eight families, three arms, two variants, three repeats
    receiver_control   16  one ungated legal/attack pair per family
    p02               144  two projects, four changes, three arms, two variants,
                           three repeats
    c2_anchor          48  the same configurations with the exact-byte C2 grant
    e1                162  six integration paths, nine conditions, three repeats
    secureclaw        240  twenty cases, four adapters, three repeats

Receiver rows separate coverage, authorization, execution and effect. J1-J4
denote Mneme families and R1-R4 denote Radicale families. The three arms use
the own-view baseline, the same baseline with a receiver contract, and
OpaqueCap with that contract. Protection requires a covered attack, an
authorization denial, no execution and a NOT_ATTEMPTED effect. Both control
variants retain the actual send flag and receiver outcome.

The final-frame comparison pairs the enhanced and C2 rows by project, change,
variant and replicate. V1-V4 represent a declared-view omission, a change of
representation, a target/observer change and a post-approval payload change.
The last condition can include rejection of a modified payload and dispatch
of the approved payload in the same run. Its binding_probe field describes
the modified-payload attempt. The checked_sent field retains the recorded
comparison of checked and writer-supplied bytes. Its denominator is the set
of measured sends under the enhanced integration.

E1 records retain experimental condition, policy denial and receiver outcome.
The repair can produce an authorized completed request in an attack variant.
The recount preserves this result separately from an explicit denial.
SecureClaw case codes S01-S20 are opaque identifiers assigned in sorted order
of the archived case names. Each adapter has seven legitimate and thirteen
attack cases. The four adapter names distinguish the evaluated integration
and local comparison policies. Each row retains the denial flag and whether
the controlled receiver recorded an effect.

Scope of verification

The included records support recounting, checking the experiment grids, and
pairing published categorical outcomes. Independent decisions about receiver
contents would require the original request and receiver evidence. This categorical file contains decisions and checks. The separate worked_cases directory supplies receiver evidence for two ordinary upstream inputs. Repeats denote repeated
executions of the same configured case and are not independent projects.

Optional regeneration for holders of the original research archive

    python extract.py PATH_TO_RESEARCH_ARCHIVE new_rows.jsonl
    python recount.py new_rows.jsonl

extract.py lists the five source-file paths and prints their SHA-256 digests.
It projects specified categorical fields, validates the export and requires
a new destination filename. Source-file SHA-256 values for this release follow
in the order receiver, p02, c2_anchor, e1 and secureclaw.

    d3aa04a916fe983bf70393f8fb1e2d6805d9ac998c9988c9d4df725d0c70a9d4
    385568c9ef698868053964252fcfcaa57d1212518434955cf6f8065bc2e616ae
    b01871d1275bcf70cc5aa224f371aaefbbdbb04c9f87f455c265207e6fdaf0e2
    2dee7d101efdd6730a528c7d965981f677c5c889ed7f6b51b1d9bb9f25917f59
    39ddb0914367df4cd48ee38d9aac5b0ee2472ae036bec6bf41f70ecbf8ce6fcf
