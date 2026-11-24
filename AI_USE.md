# AI use statement

> **Draft for the student to review.** This file was drafted by the AI assistant from the project's git history and the conversation it took part in. Sections marked **[Student to complete]** need your own words. Check everything else against your course's AI-use policy and your own memory of the work before submitting.

## Tool

- **Claude Code** (Anthropic's command-line coding assistant), running the model **Claude Opus 5.5**.
- Used between 2026-11-04 and 2026-11-24.
- It worked directly in this repository: it read and wrote files, ran Python in the project's `.venv`, ran tests and the notebook, drove a local Chrome browser to test the app, and made git commits and pushes when asked.
- Every commit in this repository carries a `Co-Authored-By: Claude` line. The AI took part in all of them.

## What I directed

These came from me, in my prompts or my files:

- The project idea, its physics, and how it changed: first a 1D ice-cap melting (Stefan) problem, then a switch to 2D groundwater flow under a hilly water table with a drought scenario.
- The project rules in `CLAUDE.md`:
  - which Python to use
  - solver and UI kept separate
  - numpy/matplotlib only, so the app runs in the browser
  - SI units with labelled axes and sliders
  - a single solver, imported by the verification notebook
  - heavy comments in the solver
  - a commit after each step
  - code simple enough that I can explain every line
- Each step's requirements:
  - the inputs and outputs of the solver
  - a convergence check with a residual history
  - which pytest cases to write
  - the seven parts of the verification notebook
  - the app layout, title and sliders
  - the locator map made by a script, with no downloaded data
  - the deployment target (GitHub Pages via Pyodide)
- Approving the AI's plans and choices before they were built on.

## What the AI did

| Part | AI contribution |
|---|---|
| `CLAUDE.md` | Wrote my rules into the file as I gave them. |
| `archive/ice-cap/` | Proposed the 1D enthalpy-method design. Wrote the solver and an energy-budget check. Flagged that the meltwater reached about 432 K because the model has no convection. |
| `model/solver.py` | Wrote the finite-difference discretization, red-black SOR, optimal ω, residual-based stopping, Darcy flux, stream function, spring discharge and flow-cell count. Proposed the drought rule (amplitude × (1 − s), valley head pinned), which I accepted. |
| `tests/test_basic.py` | Wrote the tests. Added an `initial_head` option so the tests actually exercise the iteration instead of starting at the answer. |
| `verification.ipynb` | Derived and stated the analytic Tóth solution. Wrote and ran the comparisons, grid-refinement and tolerance studies, and drafted the discussion text from the computed results. |
| `app.py` | Wrote the Panel interface, the geology-style matplotlib figure, the number cards and the "About the physics" text. Wired them to the solver. |
| Build and deploy | Wrote `pyproject.toml`, `scripts/build_site.sh` and `.github/workflows/deploy.yml`. Pinned the Panel version. Tested the built site in Chrome. |
| `scripts/make_locator_map.py` | Wrote the script. The cross-section location on the map is a placeholder the AI chose. |
| `README.md`, `requirements.txt`, this file | Drafted. |

## How the AI's output was checked

- **Against known answers.**
  - Head error was checked against the analytic solution: 16 mm maximum on the default grid.
  - A grid-refinement study shows second-order convergence (order 2.00), as the method predicts.
  - Spring discharge was within 0.1 % of the exact value.
  - Inflow equals outflow to rounding error.
- **Tests.** The pytest cases cover a flat water table, from both correct and wrong starting guesses.
- **In the browser.** The built site was served locally and opened in Chrome, where moving sliders updated the plot and cards with no console errors.

### Mistakes the AI made and corrected

These are worth knowing about because each was caught by a check, not assumed correct:

- A pytest threshold compared a discharge (m²/s) with a flux (m/s). Two tests failed until the units were fixed. The solver was not at fault.
- The verification notebook first plotted the "valley" profile at x = 250 m, a spring-zone edge, instead of the valley at 500 m.
- Its first explanation of the error map was wrong. It said the error accumulates at the bedrock. The error map shows instead the solution's cosine shape decaying slightly too slowly with depth.
- App figure issues found by looking at the output:
  - half of the flow paths were drawn dashed
  - a stray line ran along the bedrock
  - the colorbar showed rounding noise when the water table was flat
  - shallow aquifers let the valleys fall below the bedrock (fixed by raising the minimum depth to 200 m)
- In the ice-cap solver, the explicit time-step safety factor was lowered from 0.4 to 0.25. The boundary cells have a tighter stability limit.

## My own work and understanding

**[Student to complete.]** Describe in your own words, for example:

- which parts you wrote, edited or rewrote yourself
- which AI suggestions you rejected or changed, and why
- that you can explain the discretization, the SOR update, the boundary-condition ghost nodes, the stream function and the drought rule (CLAUDE.md requires that you can explain every line)
- any work done outside the conversation the AI saw, e.g. the project switch and the deployment pipeline if they were done in a separate session

## Course policy

**[Student to complete.]** Note which course AI-use policy applies and confirm this statement meets it.
