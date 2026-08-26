# QUBO Formulation

For block `b` and architecture `a`, `x[b,a]` is binary. Raw proxy area and delay are normalized by the all-RCA baseline:

```text
A~ = sum A[b,a] x[b,a] / A_baseline
D~ = (sum D[b,a] x[b,a] + sum T[b,a,c] x[b,a]x[b+1,c]) / D_baseline
C = lambda_area A~ + lambda_delay D~
```

The transition map `T` is optional; an absent key is zero. `qubo_v1` adds one-hot constraints:

```text
E(x) = C(x) + P sum_b (sum_a x[b,a] - 1)^2.
```

Using `x^2=x`, each block contributes offset `P`, linear coefficient `-P` per variable, and quadratic coefficient `2P` for every same-block pair. Objective transition coefficients remain cross-block quadratic terms.

`P` is not a magic constant. The builder computes a signed-coefficient range bound `R = sum |linear| + sum |quadratic|` and sets `P = safety_factor (R + epsilon)`. The default safety factor is 2.0. Small artifacts exhaustively prove that the lowest invalid energy is above the feasible ground state.

The sparse canonical QUBO stores diagonal terms in `linear`, strict upper-triangle terms in `quadratic`, a separate offset, variable roles, ordering, and penalty rationale.

## Ising convention

With `x_i=(1-z_i)/2`,

```text
h_i = -a_i/2 - sum_j q_ij/4
J_ij = q_ij/4
c = offset + sum_i a_i/2 + sum_ij q_ij/4.
```

The converter stores this convention and exhaustively verifies `E_QUBO(x)=E_Ising(1-2x)` to tolerance `1e-10` for small instances.
