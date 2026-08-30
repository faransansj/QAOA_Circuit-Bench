import json
from pathlib import Path

import pytest
from qiskit_ibm_runtime.fake_provider import FakeBrisbane
from typer.testing import CliRunner

import qaoa_circuit_bench.cli as cli
from conftest import make_problem
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import encode_assignment
from qaoa_circuit_bench.qaoa.adapters.qiskit import runtime
from qaoa_circuit_bench.qaoa.config import QaoaConfig
from qaoa_circuit_bench.qaoa.engine import run_qaoa
from qaoa_circuit_bench.qaoa.hardware import (
    evaluate_hardware_counts,
    normalize_qiskit_counts,
)


class _SYNTHETIC_Measurement:
    def __init__(self, counts):
        self._counts = counts

    def get_counts(self):
        return self._counts


class _SYNTHETIC_Job:
    def __init__(self, counts):
        self._counts = counts

    def result(self):
        data = type("SYNTHETIC_Data", (), {"meas": _SYNTHETIC_Measurement(self._counts)})()
        return [type("SYNTHETIC_PubResult", (), {"data": data})()]

    def job_id(self):
        return "SYNTHETIC-job"

    def metrics(self):
        return {"usage": {"seconds": 0.25}}


class _SYNTHETIC_Sampler:
    counts = {}

    def __init__(self, mode):
        self.mode = mode

    def run(self, pubs, *, shots):
        assert len(pubs) == 1
        assert not pubs[0].parameters
        assert sum(self.counts.values()) == shots
        return _SYNTHETIC_Job(self.counts)


def _verified_inputs():
    problem = make_problem()
    qubo = build_qubo(problem)
    simulator = run_qaoa(
        problem,
        qubo,
        qubo.to_ising(),
        QaoaConfig(
            depth_p=1,
            max_iterations=4,
            qaoa_parameter_initialization_seed=1,
            classical_optimizer_seed=2,
            shot_sampling_seed=3,
        ),
    )
    return cli._VerifiedQpuInputs(
        problem=problem,
        qubo=qubo,
        ising=qubo.to_ising(),
        simulator_result=simulator,
        benchmark_digest="a" * 64,
        simulator_result_sha256="b" * 64,
    )


def test_ibm_credentials_use_environment_then_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"{'QISKIT_IBM_TOKEN'}=file-token\n{'QISKIT_IBM_INSTANCE'}='file-instance'\n"
    )
    monkeypatch.delenv("QISKIT_IBM_TOKEN", raising=False)
    monkeypatch.delenv("QISKIT_IBM_INSTANCE", raising=False)

    assert runtime._credential("QISKIT_IBM_TOKEN", env_file) == "file-token"
    assert runtime._credential("QISKIT_IBM_INSTANCE", env_file) == "file-instance"
    monkeypatch.setenv("QISKIT_IBM_TOKEN", "process-token")
    assert runtime._credential("QISKIT_IBM_TOKEN", env_file) == "process-token"


def test_mock_runtime_pipeline_transpiles_samples_decodes_and_evaluates(monkeypatch):
    verified = _verified_inputs()
    feasible = encode_assignment(("rca", "rca"), verified.problem.architectures)
    infeasible = "0" * len(verified.qubo.variables)
    raw = {feasible[::-1]: 3, infeasible[::-1]: 1}
    _SYNTHETIC_Sampler.counts = raw
    monkeypatch.setattr("qiskit_ibm_runtime.SamplerV2", _SYNTHETIC_Sampler)
    backend = FakeBrisbane()
    prepared = runtime.prepare_hardware_circuit(
        verified.ising,
        1,
        verified.simulator_result.optimal_parameters,
        backend,
        optimization_level=1,
        transpiler_seed=0,
    )
    job_id, returned_raw, _, qpu_seconds = runtime.run_sampler(prepared, backend, 4)
    counts = normalize_qiskit_counts(returned_raw, len(verified.qubo.variables))
    evaluation = evaluate_hardware_counts(verified.problem, verified.qubo, counts)
    assert job_id == "SYNTHETIC-job"
    assert returned_raw == raw
    assert evaluation.feasible_probability == pytest.approx(0.75)
    assert qpu_seconds == pytest.approx(0.25)
    assert prepared.metadata.logical_qubits == len(verified.qubo.variables)
    assert prepared.metadata.two_qubit_gate_count > 0


def test_transpile_only_cli_writes_preview_without_sampler(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    benchmark = tmp_path / "benchmarks/frozen"
    simulator_result = tmp_path / "results/hardware/scaling_v1/012q/simulator/qaoa_result.json"
    benchmark.mkdir(parents=True)
    simulator_result.parent.mkdir(parents=True)
    simulator_result.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cli, "_load_verified_qpu_inputs", lambda *_: _verified_inputs())
    monkeypatch.setattr(runtime, "load_ibm_backend", lambda _: FakeBrisbane())

    def forbidden_sampler(*args, **kwargs):
        raise AssertionError("transpile-only must not submit")

    monkeypatch.setattr(runtime, "run_sampler", forbidden_sampler)
    result = CliRunner().invoke(
        cli.app,
        [
            "run-qpu",
            "--benchmark",
            str(benchmark),
            "--result",
            str(simulator_result),
            "--backend",
            "SYNTHETIC-fake_brisbane",
            "--shots",
            "4",
            "--output",
            "results/hardware/scaling_v1/012q/preview",
            "--transpile-only",
        ],
    )
    assert result.exit_code == 0, result.output
    preview = json.loads(
        (tmp_path / "results/hardware/scaling_v1/012q/preview/transpilation.json").read_text()
    )
    assert preview["transpilation"]["logical_qubits"] == 6
    assert "submitted" in result.output


def test_scaling_run_records_simulator_gap_and_expected_artifacts(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    verified = _verified_inputs()
    benchmark = tmp_path / "benchmarks/frozen"
    simulator_result = tmp_path / "results/hardware/scaling_v1/012q/simulator/qaoa_result.json"
    benchmark.mkdir(parents=True)
    simulator_result.parent.mkdir(parents=True)
    simulator_result.write_text("{}", encoding="utf-8")
    feasible = encode_assignment(("rca", "rca"), verified.problem.architectures)
    _SYNTHETIC_Sampler.counts = {feasible[::-1]: 4}
    monkeypatch.setattr(cli, "_load_verified_qpu_inputs", lambda *_: verified)
    monkeypatch.setattr(runtime, "load_ibm_backend", lambda _: FakeBrisbane())
    monkeypatch.setattr("qiskit_ibm_runtime.SamplerV2", _SYNTHETIC_Sampler)
    output = Path("results/hardware/scaling_v1/012q/run_001")
    monkeypatch.setattr(cli, "git_dirty", lambda: output.exists())

    result = CliRunner().invoke(
        cli.app,
        [
            "run-qpu",
            "--benchmark",
            str(benchmark),
            "--result",
            str(simulator_result),
            "--backend",
            "SYNTHETIC-fake_brisbane",
            "--shots",
            "4",
            "--output",
            str(output),
            "--confirm-hardware",
        ],
    )

    assert result.exit_code == 0, result.output
    assert {path.name for path in output.iterdir()} == {
        "counts.json",
        "evaluation.json",
        "run.json",
        "transpilation.json",
    }
    run = json.loads((output / "run.json").read_text())
    evaluation = json.loads((output / "evaluation.json").read_text())
    assert run["git_dirty"] is False
    assert run["simulator_expectation"] == verified.simulator_result.best_expectation
    assert run["energy_gap"] == pytest.approx(
        run["mean_sampled_qubo_energy"] - run["simulator_expectation"]
    )
    assert evaluation["energy_gap"] == run["energy_gap"]


def test_digest_failure_happens_before_backend_access(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    benchmark = tmp_path / "benchmarks/frozen"
    simulator_result = tmp_path / "results/simulator/source/qaoa_result.json"
    benchmark.mkdir(parents=True)
    simulator_result.parent.mkdir(parents=True)
    simulator_result.write_text("{}", encoding="utf-8")

    def digest_failure(*args):
        raise cli.typer.BadParameter("SYNTHETIC digest mismatch")

    def forbidden_backend(*args):
        raise AssertionError("backend accessed before digest verification")

    monkeypatch.setattr(cli, "_load_verified_qpu_inputs", digest_failure)
    monkeypatch.setattr(runtime, "load_ibm_backend", forbidden_backend)
    result = CliRunner().invoke(
        cli.app,
        [
            "run-qpu",
            "--benchmark",
            str(benchmark),
            "--result",
            str(simulator_result),
            "--backend",
            "SYNTHETIC-backend",
            "--output",
            "results/hardware/rejected",
            "--confirm-hardware",
        ],
    )
    assert result.exit_code != 0
    assert "digest mismatch" in result.output
