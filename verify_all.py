"""Verify the entire electronic supplement without starting a model or service."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    checks = [
        ("Categorical run grids and matched comparisons", ["recount.py"]),
        ("Recorded omission pair", ["omission_pair/verify.py", "--rows", "rows.jsonl"]),
        ("Omission-pair semantic checks", ["omission_pair/test_verifier.py"]),
        ("Twenty-request old/new comparison", ["paired_upstream/verify.py"]),
        ("Paired comparison checks on altered records", ["paired_upstream/test_verifier.py"]),
        ("Upstream cohort and block-level timing", ["recount_new.py"]),
        ("Worked examples and aggregate agreement", ["worked_cases/verify.py", "--csv", "upstream_compatibility.csv"]),
        ("Worked example checks on altered evidence", ["worked_cases/test_verifier.py"]),
        ("Within-M01 diagnostic", ["metadata_check/verify.py"]),
        ("Diagnostic checks on altered evidence", ["metadata_check/test_verifier.py"]),
    ]
    for title, arguments in checks:
        print(title, flush=True)
        subprocess.run([sys.executable, "-B", *arguments], cwd=HERE, check=True)
    print("All electronic supplement checks passed.")


if __name__ == "__main__":
    main()
