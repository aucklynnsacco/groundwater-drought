"""Basic sanity tests for model/solver.py.

Run from the repo root:  .venv/bin/python -m pytest tests/
"""
import numpy as np
import pytest

from model.solver import solve

B = 2800.0  # mean water-table elevation [m]
K = 1e-5    # hydraulic conductivity [m/s]


# Starting guesses below the water table [m]. The first equals the answer
# (nothing to iterate); the others are wrong, so the solver has to iterate
# its way to the uniform head.
INITIAL_GUESSES = [None, B - 50.0, B + 200.0]


@pytest.mark.parametrize("initial_head", INITIAL_GUESSES)
def test_uniform_top_head_gives_uniform_head(initial_head):
    # A = 0 makes the water-table head the same value B along the whole top.
    res = solve(A=0.0, b=B, K=K, initial_head=initial_head)

    assert res.converged
    np.testing.assert_allclose(res.top_head, B)
    # Every node should end up at B. 1 mm is far below any physical concern.
    np.testing.assert_allclose(res.head, B, rtol=0.0, atol=1e-3)


@pytest.mark.parametrize("initial_head", INITIAL_GUESSES)
def test_flat_water_table_gives_zero_flow(initial_head):
    res = solve(A=0.0, b=B, K=K, initial_head=initial_head)

    assert res.converged
    # A 1 mm head difference across one grid cell (~10 m) would give a flux
    # of about K * 1e-4 [m/s]; require the fluxes to be far below that.
    tiny_flux = K * 1e-6  # [m/s]
    np.testing.assert_allclose(res.qx, 0.0, rtol=0.0, atol=tiny_flux)
    np.testing.assert_allclose(res.qz, 0.0, rtol=0.0, atol=tiny_flux)

    # No springs, no recharge, no flow cells. Discharge is flux integrated
    # along the section [m^2/s], so its threshold is tiny_flux times length.
    L = res.x[-1] - res.x[0]  # section length [m]
    assert abs(res.spring_discharge) < tiny_flux * L
    assert abs(res.recharge_inflow) < tiny_flux * L
    assert res.n_flow_cells == 0


def test_wrong_initial_guess_needs_iterations():
    # Guards the tests above: a wrong guess must make the solver work.
    res = solve(A=0.0, b=B, initial_head=B - 50.0)
    assert res.iterations > 0
