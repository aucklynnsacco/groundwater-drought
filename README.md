# Mountain groundwater under drought

GPGN 436/536 final project. A browser app that solves steady 2D groundwater flow in a vertical cross-section beneath a hilly water table and shows how spring discharge responds when drought lowers the water table.

**Live app:** https://aucklynnsacco.github.io/ice-cap-melt/

The app runs entirely in the browser (Python compiled to WebAssembly with Pyodide), so the first load takes 20–30 s while Python starts. After that, each slider change re-runs the solver in well under a second.

## Problem

In mountain terrain the water table is a subdued copy of the topography: high under hills, low in valleys. Groundwater flows from the high water table under the hills, where rain and snowmelt recharge the aquifer, to the valleys, where it leaves the ground at springs. Following Tóth (1963), we model a vertical (x, z) slice through such a landscape:

- section length L = 2000 m, with n = 4 half-wavelengths of hills and valleys
- an aquifer of uniform hydraulic conductivity K, between impermeable bedrock and the water table
- a water table b + A cos(nπx/L), with mean elevation b and hill amplitude A

The questions: how much water reaches the springs, where does it travel, and how much does a drought reduce it?

## Governing equation

Conservation of mass with Darcy's law, q = −K∇h, for a uniform K gives Laplace's equation for the hydraulic head h(x, z) [m]:

    ∂²h/∂x² + ∂²h/∂z² = 0

| Boundary | Condition | Type |
|---|---|---|
| Top, the water table (z = b) | h = b + A cos(nπx/L) | fixed head (Dirichlet) |
| Bottom, bedrock (z = b − D) | ∂h/∂z = 0 | no flow (Neumann) |
| Sides, groundwater divides (x = 0, L) | ∂h/∂x = 0 | no flow (Neumann) |

**Drought.** Drought cuts recharge. The water table under the hills drains down, while in the valleys it stays pinned at the springs. For severity s from 0 (normal) to 1 (no recharge), the amplitude becomes A(1 − s) and the mean water table drops by A·s, so the valley head b − A is unchanged. At s = 1 the water table is flat and flow stops.

**Analytic solution** (used for verification):

    h(x, z) = b + A cos(kx) cosh(k(z − z_base)) / cosh(kD),   k = nπ/L

Its spring discharge is Q = n K A tanh(kD) [m²/s per metre of section width].

## Method

All in `model/solver.py`, using numpy only:

1. **Grid.** nx × nz nodes (default 101 × 41) covering 0 ≤ x ≤ L and z_base ≤ z ≤ z_top.
2. **Discretization.** Centred second differences for ∂²h/∂x² and ∂²h/∂z². The no-flow boundaries use mirrored ghost nodes, so the scheme stays second-order accurate.
3. **Iterative solver.** Red-black successive over-relaxation (SOR). Nodes are coloured like a chessboard so that each half-sweep is one vectorized numpy update. The over-relaxation factor ω is the optimal value for the Laplace equation on a rectangle (≈ 1.86 on the default grid).
4. **Convergence check.** After every iteration the solver records max |∇²h|, relative to its starting value. It stops when this falls below `tol` (default 10⁻⁸), and returns the full residual history and a `converged` flag.
5. **Post-processing.**
   - Darcy flux q = −K∇h from second-order differences.
   - A stream function ψ, whose contours are the flow paths.
   - Spring discharge: the trapezoid-rule integral of the upward flux through the water table.
   - Recharge inflow, integrated the same way.
   - The number of local flow cells.

The app (`app.py`) calls `solve()` once per slider change and draws head contours, flow paths and springs. It contains no physics.

### Assumptions and limitations

- **Tóth's linearization.** Head is prescribed on a flat line at the mean water-table elevation rather than on the wavy water table itself. This is reasonable when A ≪ D. The app keeps D ≥ 2A, and for display it stretches each column so the top follows the actual water table.
- **Simplified aquifer.** K is uniform and isotropic, the flow is 2D, and it is steady. Drought is represented as a new steady state, not as the decline toward it.
- **No separate topography.** The ground surface is drawn as the normal water table.

## Verification

`verification.ipynb` compares the solver with the analytic solution.

| Check | Result |
|---|---|
| Head error, default 101 × 41 grid | 9.4 mm (L2), 16.0 mm (max), against 80 m of relief |
| Order of accuracy (grid spacing 80 m → 5 m) | 2.00 |
| Spring discharge | −0.09 % on the default grid |
| Inflow vs. outflow | equal to rounding error |
| Stopping tolerance | error stops changing below about 10⁻⁷ |

`tests/test_basic.py` checks that a flat water table gives uniform head and zero flow, including when the solver starts from a wrong initial guess.

## Repository layout

    model/solver.py               solver: solve(), water_table_head(), drought_water_table()
    app.py                        Panel interface (UI only)
    verification.ipynb            analytic comparison, grid refinement, tolerance study
    tests/test_basic.py           pytest sanity checks
    scripts/build_site.sh         builds the Pyodide site into site/
    scripts/make_locator_map.py   draws assets/locator_map.svg
    .github/workflows/deploy.yml  builds and deploys to GitHub Pages on every push to main
    archive/ice-cap/              earlier ice-cap melting project, kept for reference

## Usage

Set up once (Python 3.9 or newer):

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt

Run the tests:

    .venv/bin/python -m pytest tests/

Re-run the verification notebook and save its outputs (takes about 10 s):

    .venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace verification.ipynb

To open the notebook interactively, also install JupyterLab (`.venv/bin/python -m pip install jupyterlab`).

Run the app locally with a Python server:

    .venv/bin/python -m panel serve app.py --static-dirs assets=./assets --show

Build and test the browser version exactly as it is deployed:

    scripts/build_site.sh
    .venv/bin/python -m http.server -d site 8000      # then open http://localhost:8000

Deploy by pushing to `main`. The GitHub Actions workflow rebuilds `site/` and publishes it to GitHub Pages.

Regenerate the locator map after editing the cross-section location in the script:

    .venv/bin/python scripts/make_locator_map.py

## Example

From the repository root:

```python
import numpy as np
from model.solver import solve

# Default section: L = 2000 m, D = 300 m, b = 2800 m, A = 40 m, n = 4, K = 1e-5 m/s
normal = solve()
drought = solve(drought_severity=0.5)

print(f"normal : {normal.spring_discharge_per_day:.1f} m^3/day per m, "
      f"{normal.n_flow_cells} flow cells, {normal.iterations} iterations, "
      f"converged={normal.converged}")
print(f"drought: {drought.spring_discharge_per_day:.1f} m^3/day per m "
      f"({100 * (drought.spring_discharge / normal.spring_discharge - 1):+.0f} %)")

# Exact discharge for comparison: Q = n K A tanh(n pi D / L)
Q_exact = 4 * 1e-5 * 40.0 * np.tanh(4 * np.pi * 300.0 / 2000.0) * 86400
print(f"analytic (normal): {Q_exact:.1f} m^3/day per m")
```

Expected output:

    normal : 131.9 m^3/day per m, 4 flow cells, 273 iterations, converged=True
    drought: 65.1 m^3/day per m (-51 %)
    analytic (normal): 132.0 m^3/day per m

The app shows the same numbers with its default sliders. Switch to **Drought** at 50 % severity and the discharge card drops from 131.9 to 65.1 m³/day per m (−51 %). There are still 4 flow cells, and the springs remain in the valleys at x = 500 m and 1500 m.

## Reference

Tóth, J. (1963). A theoretical analysis of groundwater flow in small drainage basins. *Journal of Geophysical Research*, 68(16), 4795–4812.

## AI use

See [AI_USE.md](AI_USE.md).
