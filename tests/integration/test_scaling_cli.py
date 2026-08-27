import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from qaoa_circuit_bench.cli import app


def test_run_qaoa_selects_an_explicit_12q_problem(monkeypatch, tmp_path):
    root = Path(__file__).parents[2]
    monkeypatch.chdir(tmp_path)
    protocol = Path("protocol.yaml")
    protocol.write_text(
        yaml.safe_dump(
            {
                "mode": "statevector",
                "depth_p": 1,
                "optimizer": "COBYLA",
                "max_iterations": 4,
                "restarts": 1,
                "shots": 128,
                "qaoa_parameter_initialization_seed": 11,
                "classical_optimizer_seed": 12,
                "shot_sampling_seed": 13,
            }
        ),
        encoding="utf-8",
    )
    problem_id = "adder_block_select_n8_b4_seed0002"
    result = CliRunner().invoke(
        app,
        [
            "run-qaoa",
            "--benchmark",
            str(root / "benchmarks/v0.1.0"),
            "--protocol",
            str(protocol),
            "--problem-id",
            problem_id,
            "--output",
            "results/simulator/12q-test",
        ],
    )
    assert result.exit_code == 0, result.output
    run = json.loads(Path("results/simulator/12q-test/qaoa_result.json").read_text())
    manifest = json.loads(Path("results/simulator/12q-test/run_manifest.json").read_text())
    assert run["problem_id"] == problem_id
    assert run["num_parameters"] == 2
    assert all(len(sample["bitstring"]) == 12 for sample in run["probabilities"])
    assert sum(sample["probability"] for sample in run["probabilities"]) == pytest.approx(1.0)
    assert manifest["problem_id"] == problem_id


def test_run_qaoa_rejects_an_unknown_problem_id(monkeypatch, tmp_path):
    root = Path(__file__).parents[2]
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        app,
        [
            "run-qaoa",
            "--benchmark",
            str(root / "benchmarks/v0.1.0"),
            "--protocol",
            str(root / "configs/qaoa_ideal_smoke.yaml"),
            "--problem-id",
            "missing",
            "--output",
            "results/simulator/missing",
        ],
    )
    assert result.exit_code != 0
    assert "problem_id not found" in result.output
