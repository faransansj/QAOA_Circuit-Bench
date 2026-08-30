"""Watch submitted Stage 2 IBM Runtime jobs."""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from qiskit_ibm_runtime import QiskitRuntimeService

from qaoa_circuit_bench.qaoa.adapters.qiskit.runtime import _credential

ROOT = Path(__file__).resolve().parents[2]
SUBMISSIONS = ROOT / "artifacts/stage2_compact_scaling_hardware_v1/submissions.json"
TERMINAL = {"DONE", "ERROR", "CANCELLED"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=0, help="refresh seconds; 0 checks once")
    args = parser.parse_args()
    service = QiskitRuntimeService(
        channel="ibm_quantum_platform",
        token=_credential("QISKIT_IBM_TOKEN"),
        instance=_credential("QISKIT_IBM_INSTANCE"),
    )
    submissions = json.loads(SUBMISSIONS.read_text())["submissions"]
    while True:
        recent = {
            job.job_id(): job for job in service.jobs(limit=100, backend_name="ibm_pittsburgh")
        }
        rows = []
        for item in submissions:
            job = recent.get(item["job_id"])
            status = str(job.status()) if job is not None else "NOT_IN_RECENT_100"
            rows.append((item["compact_qubits"], item["repeat"], item["job_id"], status))
        print(f"\n{datetime.now().isoformat(timespec='seconds')}")
        for scale, repeat, job_id, status in rows:
            print(f"{scale:>3}Q  repeat {repeat}  {status:<10}  {job_id}")
        counts = Counter(row[3] for row in rows)
        print("summary:", " ".join(f"{key}={value}" for key, value in sorted(counts.items())))
        if not args.interval or all(row[3] in TERMINAL for row in rows):
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
