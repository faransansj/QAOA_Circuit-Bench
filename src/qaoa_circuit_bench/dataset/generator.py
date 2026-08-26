"""Deterministic benchmark dataset generation."""

import shutil
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import yaml

from qaoa_circuit_bench import __version__
from qaoa_circuit_bench.circuits.verification import verify_arithmetic, yosys_status
from qaoa_circuit_bench.circuits.verilog import (
    GENERATORS,
    generate_mixed,
    interface_is_valid,
)
from qaoa_circuit_bench.formulations.ising_converter import qubo_to_ising
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
    ObjectiveProfile,
    analytical_proxy_metrics,
)
from qaoa_circuit_bench.problems.decoder import variable_map
from qaoa_circuit_bench.schema.benchmark import (
    BenchmarkManifest,
    EnvironmentInfo,
    GeneratorInfo,
    InstanceMetadata,
    SeedManifest,
)
from qaoa_circuit_bench.schema.problem import ApplicationSpec, DesignSpace, make_blocks
from qaoa_circuit_bench.solvers.exact_design_space import solve_design_space
from qaoa_circuit_bench.solvers.local_search import solve_local_search
from qaoa_circuit_bench.utils.canonical_json import write_json
from qaoa_circuit_bench.utils.hashing import sha256_file
from qaoa_circuit_bench.utils.provenance import (
    git_commit,
    git_dirty,
    platform_info,
    python_version,
)


def _mapping(value: object, name: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping")
    return {str(key): item for key, item in value.items()}


def _list(value: object, name: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def _number(value: object, name: str) -> float:
    if not isinstance(value, (int, float, str)):
        raise ValueError(f"{name} must be numeric")
    return float(value)


def _integer(value: object, name: str) -> int:
    number = _number(value, name)
    if not number.is_integer():
        raise ValueError(f"{name} must be an integer")
    return int(number)


def _write_yaml(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")


def load_generation_config(path: Path) -> dict[str, object]:
    return _mapping(yaml.safe_load(path.read_text(encoding="utf-8")), "configuration")


def _objective_profiles(config: dict[str, object]) -> list[ObjectiveProfile]:
    raw = config.get("objectives")
    if not isinstance(raw, list):
        raise ValueError("objectives must be a list")
    return [ObjectiveProfile.model_validate(item) for item in raw]


def generate_benchmark(config_path: Path, output: Path) -> Path:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    config = load_generation_config(config_path)
    benchmark = _mapping(config["benchmark"], "benchmark")
    instances_config = _mapping(config["instances"], "instances")
    formulation = _mapping(config["formulation"], "formulation")
    penalty_config = _mapping(formulation["penalty"], "penalty")
    reference_config = _mapping(config["reference"], "reference")
    validation_config = _mapping(config["validation"], "validation")
    seeds = SeedManifest.model_validate(config["seeds"])
    profiles = _objective_profiles(config)
    selected_objective = next(
        profile for profile in profiles if profile.id == formulation.get("objective")
    )
    bit_widths = [
        _integer(width, "bit width")
        for width in _list(instances_config["bit_widths"], "bit_widths")
    ]
    architectures = [
        str(item) for item in _list(instances_config["architectures"], "architectures")
    ]
    raw_layouts = _mapping(instances_config["block_layouts"], "block_layouts")
    instance_root = output / "instances"
    instance_root.mkdir()

    for sequence, width in enumerate(bit_widths, start=1):
        layout = [
            _integer(item, "block width") for item in _list(raw_layouts[str(width)], "block layout")
        ]
        problem_id = f"adder_block_select_n{width}_b{len(layout)}_seed{sequence:04d}"
        instance = instance_root / problem_id
        spec = ApplicationSpec(
            problem_id=problem_id,
            bit_width=width,
            blocks=make_blocks(layout),
        )
        metrics = analytical_proxy_metrics(set(layout))
        problem = BlockArchitectureProblem(
            spec=spec,
            architectures=architectures,
            metrics=metrics,
            transitions={},
            objective=selected_objective,
        )
        qubo = build_qubo(
            problem,
            formulation_id=str(formulation["id"]),
            safety_factor=_number(penalty_config["safety_factor"], "safety factor"),
        )
        ising = qubo_to_ising(qubo)
        reference = solve_design_space(
            problem,
            qubo,
            max_candidates=_integer(
                reference_config["exact_design_space_max_candidates"], "candidate limit"
            ),
        )
        if reference.status != "proven_optimal":
            raise RuntimeError(f"reference solution unavailable for {problem_id}")
        optimal_assignment = [
            reference.optimal_designs[0].assignment[str(index)] for index in range(len(layout))
        ]

        _write_yaml(instance / "application/spec.yaml", spec.model_dump(mode="json"))
        (instance / "application/baseline.v").write_text(
            GENERATORS[spec.baseline_architecture](width), encoding="utf-8"
        )
        write_json(
            instance / "application/design_space.json",
            DesignSpace(
                num_blocks=len(layout),
                architectures=architectures,
                num_designs=len(architectures) ** len(layout),
            ).model_dump(mode="json"),
        )
        write_json(
            instance / "application/architecture_metrics.json",
            {
                "metric_source": "analytical_proxy",
                "architectures": architectures,
                "metrics": [metric.model_dump(mode="json") for metric in metrics],
                "transitions": problem.transitions,
            },
        )
        write_json(
            instance / "application/decoder.json",
            {
                "encoding": "one_hot_per_block",
                "architectures": architectures,
                "num_blocks": len(layout),
                "variable_ordering": [variable.name for variable in qubo.variables],
            },
        )
        for architecture in architectures:
            (instance / f"circuits/{architecture}.v").parent.mkdir(parents=True, exist_ok=True)
            (instance / f"circuits/{architecture}.v").write_text(
                GENERATORS[architecture](width), encoding="utf-8"
            )
        (instance / "circuits/optimal_reference.v").write_text(
            generate_mixed(width, layout, optimal_assignment), encoding="utf-8"
        )
        for profile in profiles:
            _write_yaml(
                instance / f"objectives/{profile.id}.yaml",
                profile.model_dump(mode="json"),
            )
        formulation_root = instance / f"formulations/{formulation['id']}"
        qubo.to_json(formulation_root / "qubo.json")
        write_json(formulation_root / "variable_map.json", variable_map(qubo))
        write_json(
            formulation_root / "penalties.json",
            {
                "strategy": qubo.metadata.penalty_strategy,
                "objective_range_bound": qubo.metadata.objective_range,
                "safety_factor": qubo.metadata.safety_factor,
                "epsilon": 1e-9,
                "penalty": qubo.metadata.penalty,
            },
        )
        write_json(formulation_root / "ising.json", ising.model_dump(mode="json"))
        write_json(
            formulation_root / "validation.json",
            {"status": "pending", "floating_tolerance": validation_config["floating_tolerance"]},
        )
        write_json(
            instance / "references/exact_solution.json",
            reference.model_dump(mode="json"),
        )
        baseline = solve_local_search(qubo, seed=seeds.classical_optimizer, restarts=16)
        write_json(
            instance / "references/classical_baselines.json",
            {
                "local_search": {
                    "status": baseline.status,
                    "bitstring": baseline.bitstring,
                    "energy": baseline.energy,
                    "evaluations": baseline.evaluations,
                    "seed": seeds.classical_optimizer,
                }
            },
        )
        exhaustive = width <= _integer(
            validation_config["require_exhaustive_equivalence_up_to_width"],
            "exhaustive equivalence width",
        )
        records = [
            verify_arithmetic(width, exhaustive=exhaustive, seed=seeds.candidate_generation),
            yosys_status(),
        ]
        write_json(
            instance / "references/verification.json",
            {"records": [record.model_dump(mode="json") for record in records]},
        )
        write_json(
            instance / "metadata.json",
            InstanceMetadata(
                problem_id=problem_id,
                bit_width=width,
                block_layout=layout,
                num_qubo_variables=len(qubo.variables),
                num_quadratic_terms=len(qubo.quadratic),
            ).model_dump(mode="json"),
        )
        if not all(
            interface_is_valid((instance / f"circuits/{architecture}.v").read_text(), width)
            for architecture in architectures
        ):
            raise RuntimeError(f"generated Verilog interface invalid for {problem_id}")

    _write_splits(output, [path.name for path in sorted(instance_root.iterdir())], seeds)
    shutil.copyfile(config_path, output / "generation_config.yaml")
    write_json(output / "seed_manifest.json", seeds.model_dump(mode="json"))
    dependency_hash = sha256_file(Path("uv.lock")) if Path("uv.lock").exists() else None
    manifest = BenchmarkManifest(
        benchmark_name=str(benchmark["name"]),
        benchmark_version=str(benchmark["version"]),
        status="draft",
        objectives=[profile.id for profile in profiles],
        generator=GeneratorInfo(
            package_version=__version__, git_commit=git_commit(), git_dirty=git_dirty()
        ),
        environment=EnvironmentInfo(
            python_version=python_version(),
            platform=platform_info(),
            dependency_lock_sha256=dependency_hash,
        ),
        instance_count=len(bit_widths),
        created_at_utc=datetime.now(UTC).isoformat(),
    )
    write_json(output / "benchmark_manifest.json", manifest.model_dump(mode="json"))
    return output


def _write_splits(root: Path, problem_ids: list[str], seeds: SeedManifest) -> None:
    rng = np.random.Generator(np.random.PCG64DXSM(seeds.split_assignment))
    ordered = list(problem_ids)
    rng.shuffle(ordered)
    buckets: dict[str, list[str]] = {
        "development": [],
        "tuning": [],
        "evaluation": [],
    }
    names = list(buckets)
    for index, problem_id in enumerate(ordered):
        buckets[names[index % len(names)]].append(problem_id)
    for name, values in buckets.items():
        path = root / f"splits/{name}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{value}\n" for value in sorted(values)), encoding="utf-8")
