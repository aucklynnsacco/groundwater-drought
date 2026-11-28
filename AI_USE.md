# AI use statement

## Tool

- **Claude Code** (Anthropic's command-line coding assistant), running the model **Claude Opus 5.5**.
- Used between 2026-11-04 and 2026-11-28.
- It worked directly in this repository: it read and wrote files, ran Python in the project's `.venv`, ran tests and the notebook, drove a local Chrome browser to test the app, and made git commits.
- Every commit in this repository carries a `Co-Authored-By: Claude` line.

## What I directed

These came from my prompts or my files:

- The project idea, its physics, and how it changed: first a 1D ice-cap melting (Stefan) problem, then a switch to 2D groundwater flow under a hilly water table with a drought scenario.
- The project rules in `CLAUDE.md`:
  - which Python to use
  - solver and UI kept separate
  - numpy/matplotlib only, so the app runs in the browser
  - SI units with labelled axes and sliders
  - a single solver, imported by the verification notebook
  - heavy comments in the solver
  - a commit after each step
- Each step's requirements:
  - the inputs and outputs of the solver
  - a convergence check with a residual history
  - which pytest cases to write
  - the seven parts of the verification notebook
  - the app layout, title and sliders
  - the deployment target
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

- Originally, my idea for this project was to look at how volcanic or geothermal heat melted ice caps. I decided after presenting my idea in class that I wanted to switch my project to something more universally applicable, The question I decided to ask is: A hilly water table drives local and regional flow cells that feed springs. What happens to flow as drought lowers and flattens the water table?
- **Understanding:**
  - The x-axis is the distance across the mountain in meters, from 0 to 2,000. Hill crests are located at 0m, 1000m, and 2000m. Valleys are located at 500m and 1500m.
  - The y-axis is the height above sea levels in meters.
  - Each color is the water level at that spot (the head)
    -   Yellow is high, about 2840 m, under the hills.
    -   Purple is low, about 2760 m, at the valleys.
    -   The default is 2800 m, plus or minus the 40 m hill height.
  - The white lines and arrows are the waters path, the lines crowd together near the springs which shows the flow concentrating there.
  - The white line is the water table
  - The thick orange colored lines mark the springs. Water doesn't leave at a single point. It leaves across a wide zone, and the dot marks the middle.
  - The grey area is bedrock, no water crosses it.
  - Under drought, a tan layer and a green line appear. The tan layer is soil above the lowered water table that isn't full of water, and the green line is the ground surface.
  - **The three numbers at the top:**
    - Total spring discharge: how much water leaves through all the springs, in cubic metres per day for each metre along the mountain's length. At the defaults it's about 132.
    - Change from normal: Compares the drought case to the normal one
    - Number of flow cells: Counts the separate loops, one for each hill-and-valley pair. The default has 4.
  - **The sliders:**
    - Aquifer depth D: How thick the water-bearing rock is. A thin aquifer squeezes the paths and reduces flow, but depth matters little once it's more than a few hundred metres, because the hills are only 500 m apart. Going from 300 m to 1000 m adds about 5%.
    - Hydraulic conductivity K: How easily the rock lets water through. 1e-5 m/s is roughly sandy, and 1e-7 is more like silty or tight rock. The colours and white lines don't change when you move it. Only the amount of water does. Set K to one tenth and discharge falls to one tenth, about 13.2.
    - Mean water-table elevation b: How high the water sits above sea level. It slides the whole picture up or down and changes nothing about the flow, because flow depends on differences in water level and not on how high they are.
    - Hill amplitude A: How much higher the water table is under the hills than in the valleys. More difference means more push, so doubling A roughly doubles the discharge.
    - Normal or Drought and severity: At 0% nothing changes, and at 100% the water table is flat and nothing flows.
  - **What the drought does:** With less rain and snowmelt, the water table under the hills sinks. The valleys stay where they are, because that's where the springs sit. The hill-to-valley difference shrinks, so there is less push. At 50% severity the springs drop from about 131.9 to 65.1, which is −51%. The springs flow weaker.
  - **Why this matters:**
  -   In dry seasons and droughts, mountain streams are held up largely by groundwater seeping out of springs like these.
  -   Towns, ranches and wildlife depend on that water.
  -   Hydrogeologists use models like this to see where water enters, where it comes out, and how long the trip takes. If something contaminates the ground at a hilltop, the model shows where it would appear and roughly how fast.



## Course policy

The final-project instructions expect AI use. 
