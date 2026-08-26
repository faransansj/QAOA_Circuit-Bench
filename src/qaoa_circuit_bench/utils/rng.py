"""Explicit stage-seeded RNG. No hidden global state."""

import numpy as np

RNG_LIBRARY = "numpy"
BIT_GENERATOR = "PCG64DXSM"


def make_rng(seed: int) -> np.random.Generator:
    """Create a PCG64DXSM generator from an explicit stage seed."""
    return np.random.Generator(np.random.PCG64DXSM(seed))
