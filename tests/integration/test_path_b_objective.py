import json
import subprocess
import sys
from pathlib import Path

import pytest


def test_sizing_only_objective_is_frozen_and_reproducible() -> None:
    root = Path(__file__).parents[2]
    package = root / "benchmarks/csla_nangate45_repro_v1"
    subprocess.run(
        [sys.executable, str(package / "objective/build_objective.py")],
        cwd=root,
        check=True,
    )
    scope = json.loads((package / "objective/scope_v1.json").read_text())
    objective = json.loads((package / "objective/objective_v1.json").read_text())

    assert scope["status"] == "FROZEN_SCOPE"
    assert scope["buffer_insertion"]["included"] is False
    assert scope["natural_one_hot_sizing_variables"] == 231
    assert scope["compact_sizing_estimate"] == 142
    assert scope["compact_sizing_estimate_is_final"] is False

    assert objective["status"] == "FROZEN_OBJECTIVE_SEMANTICS"
    assert objective["weights"] == pytest.approx({"area": 1 / 3, "delay": 1 / 3, "leakage": 1 / 3})
    assert objective["metrics"]["dynamic_power"]["included"] is False
    assert objective["criticality"]["endpoint_count"] == 18
    assert objective["baseline"]["raw"]["area"] == pytest.approx(110.39)
    assert objective["baseline"]["raw"]["leakage"] == pytest.approx(2517.59563)
    bound = objective["penalty"]["maximum_missing_choice_advantage"]
    margin = objective["penalty"]["numerical_margin"]
    assert objective["penalty"]["lambda"] == pytest.approx(bound + margin)
    assert margin == pytest.approx(max(1e-9, bound * 1e-9))
