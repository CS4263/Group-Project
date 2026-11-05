"""Collect Solution A's per-case results from the verify.py logs into docs/timing/csp_v2.csv.

The logs in logs/ (git ignored) come from separate runs of verify.py; each case must appear
exactly once across them. The time limit for Solution A is 800 s: a case past it is a timeout.
The four cases that timed out at verify.py's 180 s limit were rerun with the 800 s limit by a
teammate; those results are not in the logs and are applied from RERUNS below.
Columns: case, csp_s, outcome (valid, invalid, timeout, unproven), travel, source.

    python3 scripts/csp_logs_to_csv.py
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIME_LIMIT = 800
RERUNS = {  # reruns at the 800 s limit, reported by the teammate who ran Solution A
    "case_054": {"csp_s": TIME_LIMIT, "outcome": "timeout", "travel": ""},
    "case_055": {"csp_s": TIME_LIMIT, "outcome": "timeout", "travel": ""},
    "case_059": {"csp_s": 268.542, "outcome": "valid", "travel": "638"},
    "case_067": {"csp_s": TIME_LIMIT, "outcome": "timeout", "travel": ""},
}
LINE = re.compile(r"^(case_\d{3})\.json\s+([\d.]+)s\s+(VALID|INVALID|TIMEOUT|UNPROVEN)(?:\s+travel (\d+))?")


def main():
    rows = {}
    for log in sorted((ROOT / "logs").glob("verify_*.log")):
        for line in log.read_text(encoding="utf-8").splitlines():
            m = LINE.match(line)
            if not m:
                continue
            case, seconds, outcome, travel = m.groups()
            if case in rows:
                raise SystemExit(f"{case} appears in both {rows[case]['source']} and {log.name}")
            rows[case] = {"case": case, "csp_s": float(seconds), "outcome": outcome.lower(),
                          "travel": travel or "", "source": log.name}
    for case, result in RERUNS.items():
        if rows.get(case, {}).get("outcome") != "timeout":
            raise SystemExit(f"{case} is not a timeout in the logs, so the rerun does not apply")
        rows[case] = {"case": case, **result, "source": "rerun at 800 s limit"}
    expected = {f"case_{n:03d}" for n in range(1, 73)}
    if set(rows) != expected:
        raise SystemExit(f"missing {sorted(expected - set(rows))}, unexpected {sorted(set(rows) - expected)}")
    out = ROOT / "docs/timing/csp_v2.csv"
    with open(out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["case", "csp_s", "outcome", "travel", "source"])
        writer.writeheader()
        writer.writerows(rows[c] for c in sorted(rows))
    print(f"{len(rows)} cases written to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
