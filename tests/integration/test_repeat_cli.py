import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from qaoa_circuit_bench.cli import app


def test_repeat_summary_cli_writes_json_report_and_checksums(monkeypatch, tmp_path):
    source = Path(__file__).parents[2] / "results/hardware/qpu-smoke-20260826T035950Z/run.json"
    monkeypatch.chdir(tmp_path)
    run = Path("results/hardware/run-1")
    run.mkdir(parents=True)
    (run / "run.json").write_bytes(source.read_bytes())

    result = CliRunner().invoke(
        app,
        [
            "summarize-qpu-repeats",
            "--run",
            str(run),
            "--output",
            "results/hardware/repeat-summary",
        ],
    )
    assert result.exit_code == 0, result.output
    output = Path("results/hardware/repeat-summary")
    summary = json.loads((output / "summary.json").read_text())
    assert summary["run_count"] == 1
    assert summary["job_ids"] == ["da76cke0ukec7382sl40"]
    assert summary["mean_sampled_qubo_energy"]["sample_stddev"] is None
    assert "IBM QPU repeat summary" in (output / "report.md").read_text()
    checksum_lines = (output / "checksums.sha256").read_text().splitlines()
    assert len(checksum_lines) == 2
    assert all(line.endswith(("  report.md", "  summary.json")) for line in checksum_lines)


def test_repeat_protocol_is_bound_to_the_committed_baseline_run():
    root = Path(__file__).parents[2]
    protocol = yaml.safe_load(
        (root / "protocols/hardware/repeat_v0.1.yaml").read_text(encoding="utf-8")
    )
    run = json.loads(
        (root / "results/hardware/qpu-smoke-20260826T035950Z/run.json").read_text(encoding="utf-8")
    )
    assert protocol["completed_runs"] == 1
    assert protocol["remaining_runs"] == 2
    assert protocol["baseline_run"]["job_id"] == run["job_id"]
    assert protocol["fixed"]["benchmark_digest"] == run["benchmark_digest"]
    assert protocol["fixed"]["simulator_result_sha256"] == run["simulator_result_sha256"]
    assert protocol["fixed"]["parameters"] == run["parameters"]
