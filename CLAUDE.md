# Project: Groundwater flow under a hilly water table with a drought scenario (GPGN 436/536 final project)
Goal: a 2D (x, z) vertical cross-section of steady groundwater flow in a mountain aquifer. Solve Laplace's equation for hydraulic head (elliptic PDE) with finite differences and an iterative solver that I implement myself. The user sets water-table shape, aquifer depth, hydraulic conductivity, and a drought severity. The app shows head contours, flow vectors, and spring discharge.

Rules:
- Always run Python and pip as .venv/bin/python and .venv/bin/python -m pip. Never run conda commands.
- Keep simulation code in model/solver.py with NO UI imports. Keep interface code in app.py.
- The app must run in the browser via Pyodide. Use only numpy and matplotlib in the main solver. scipy may be used only for cross-checks. No numba, multiprocessing, or network calls.
- Deploy with panel convert --to pyodide-worker and a GitHub Actions workflow to GitHub Pages.
- Use SI units. Label every plot axis and slider with units.
- verification.ipynb must import model/solver.py. Never write a second solver.
- Comment the solver heavily. Say which term of the PDE each block implements.
- Commit after each completed step with a clear message.
- Prefer simple, readable code. I must be able to explain every line.
