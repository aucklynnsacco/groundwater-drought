"""Panel interface. Only imports and calls model/solver.py."""
from functools import lru_cache

import numpy as np
import panel as pn
from matplotlib.figure import Figure

from model.solver import solve, water_table_head

pn.extension()

# ---------------------------------------------------------------------------
# Fixed settings
# ---------------------------------------------------------------------------
L = 2000.0    # section length [m]
N_HALF = 4    # number of half-wavelengths of the water table [-]
NX, NZ = 101, 41  # grid nodes in x and z [-]

# Colors for the dark theme and the geology-style figure
BACKGROUND = "#181818"   # figure background, close to the template's
TEXT = "#d9d9d9"
UNSATURATED = "#c8a46e"  # dry sediment above the water table (tan)
BEDROCK = "#4a4a4a"      # impermeable base (grey)
GROUND_LINE = "#6b8f3a"  # vegetated ground surface (green)
WATER = "#3fa9f5"        # accent color of the page (blue)
WATER_TABLE = "white"    # water-table line, visible over every head color
SPRING = "#ff9f1c"       # spring discharge zones and markers (orange)
HEAD_CMAP = "viridis"    # filled head contours
FLOW_LINES = "#c8c8c8"   # streamlines and flow arrows (light grey)

# ---------------------------------------------------------------------------
# Sidebar widgets (every slider name carries its unit)
# ---------------------------------------------------------------------------
# D starts at 200 m, twice the largest hill amplitude, so the water table
# never dips below the bedrock and A stays small compared with D (the model's
# flat-top approximation needs that).
depth = pn.widgets.FloatSlider(
    name="Aquifer depth below mean water table D [m]",
    start=200.0, end=1000.0, step=10.0, value=300.0,
)
conductivity = pn.widgets.DiscreteSlider(
    name="Hydraulic conductivity K [m/s]",
    options={"1e-8": 1e-8, "1e-7": 1e-7, "1e-6": 1e-6,
             "1e-5": 1e-5, "1e-4": 1e-4, "1e-3": 1e-3},
    value=1e-5,
)
mean_elevation = pn.widgets.FloatSlider(
    name="Mean water-table elevation b [m a.s.l.]",
    start=1500.0, end=4000.0, step=10.0, value=2800.0,
)
amplitude = pn.widgets.FloatSlider(
    name="Hill amplitude A [m]",
    start=0.0, end=100.0, step=1.0, value=40.0,
)
scenario = pn.widgets.RadioButtonGroup(
    name="Scenario", options=["Normal", "Drought"], value="Normal",
    button_type="primary",
)
severity = pn.widgets.IntSlider(
    name="Drought severity [%]", start=0, end=100, step=5, value=50,
    # Only used in the Drought scenario, so grey it out otherwise.
    disabled=pn.bind(lambda s: s == "Normal", scenario),
)


# ---------------------------------------------------------------------------
# Running the model
# ---------------------------------------------------------------------------
def drought_fraction(scen, sev):
    """Drought severity as a fraction 0-1; zero in the Normal scenario."""
    return sev / 100.0 if scen == "Drought" else 0.0


@lru_cache(maxsize=32)
def run_model(D, K, b, A, severity_fraction):
    """Call the solver. Returns None if drought drains the aquifer completely.

    lru_cache remembers recent results, so the figure and the three cards
    share one solver run per slider change instead of running it four times.
    """
    try:
        return solve(L=L, D=D, b=b, A=A, n=N_HALF, K=K,
                     drought_severity=severity_fraction, nx=NX, nz=NZ)
    except ValueError:
        # solve() refuses a water table below the bedrock: the aquifer is dry.
        return None


def spring_zones(mask):
    """(first, last) node index of each run of True values in mask."""
    zones = []
    start = None
    for i, wet in enumerate(mask):
        if wet and start is None:
            start = i
        if start is not None and (not wet or i == len(mask) - 1):
            zones.append((start, i if wet else i - 1))
            start = None
    return zones


# ---------------------------------------------------------------------------
# Figure: geology-style cross-section with model results
# ---------------------------------------------------------------------------
def style_axes(ax):
    """Dark-theme colors for one axes."""
    ax.set_facecolor(BACKGROUND)
    ax.tick_params(colors=TEXT)
    for spine in ax.spines.values():
        spine.set_color("#555555")


def plot_section(D, K, b, A, scen, sev):
    res = run_model(D, K, b, A, drought_fraction(scen, sev))
    x = np.linspace(0.0, L, NX)
    ground = water_table_head(x, b, A, N_HALF, L)  # see note below
    z_base = b - D
    bedrock_bottom = z_base - 0.15 * D

    fig = Figure(figsize=(11, 5.8), facecolor=BACKGROUND)
    ax = fig.subplots()
    style_axes(ax)

    # Bedrock and ground surface. The model has no separate topography: the
    # ground is taken to be the normal (no-drought) water table, so under
    # drought the gap between them is the newly unsaturated zone.
    ax.fill_between(x, bedrock_bottom, z_base, color=BEDROCK, hatch="//",
                    edgecolor="#5e5e5e", lw=0, label="Impermeable bedrock")

    # Unsaturated zone and ground surface. In the Normal view the water table
    # is the ground, so there is nothing to show; draw them (and so list them
    # in the legend) only where the water table has dropped below the ground.
    water_level = np.full_like(x, z_base) if res is None else res.top_head
    if np.max(ground - water_level) > 0.01:  # more than 1 cm anywhere
        ax.fill_between(x, water_level, ground, color=UNSATURATED, label="Unsaturated zone")
        ax.plot(x, ground, color=GROUND_LINE, lw=2.5, label="Ground surface", zorder=3)

    if res is None:
        ax.text(L / 2, z_base + 0.5 * (ground.max() - z_base),
                "Water table has fallen below the bedrock:\nthe aquifer and springs are dry",
                ha="center", va="center", color=TEXT, fontsize=13)
    else:
        wt = res.top_head

        # The solver works on a rectangle whose top is the mean water table
        # (Toth's approximation). For display, stretch each column so its
        # top follows the real water table. The stretch is at most A/D.
        X, Z = np.meshgrid(res.x, res.z)
        z_top = res.z[-1]
        Z_plot = z_base + (Z - z_base) * (wt - z_base) / (z_top - z_base)

        # Head: filled contours
        # Color levels span the head range, but at least 1 m so a flat water
        # table does not turn rounding noise into colors.
        h_lo, h_hi = res.head.min(), res.head.max()
        if h_hi - h_lo < 1.0:
            h_lo, h_hi = h_lo - 0.5, h_hi + 0.5
        cf = ax.contourf(X, Z_plot, res.head, levels=np.linspace(h_lo, h_hi, 21),
                         cmap=HEAD_CMAP)
        cbar = fig.colorbar(cf, ax=ax, pad=0.015)
        cbar.set_label("Hydraulic head h [m]", color=TEXT)
        cbar.ax.tick_params(colors=TEXT)
        cbar.ax.yaxis.get_major_formatter().set_useOffset(False)  # full values, no "+2.8e3"
        cbar.outline.set_edgecolor("#555555")

        # Streamlines: contours of the stream function. Equal spacing in psi
        # means equal flow between neighbouring lines. An even number of
        # levels skips psi = 0, which only traces the bedrock and the divides.
        # linestyles="solid" stops matplotlib dashing the negative levels.
        psi = res.stream_function
        psi_max = np.abs(psi).max()
        if psi_max > 0.0:
            levels = np.linspace(-psi_max, psi_max, 18)[1:-1]
            ax.contour(X, Z_plot, psi, levels=levels, colors=FLOW_LINES,
                       linewidths=0.6, linestyles="solid", alpha=0.6)
            ax.plot([], [], color=FLOW_LINES, lw=0.6, label="Flow path")

            # Arrows show flow direction on a sparse set of nodes
            step_x, step_z = NX // 16, NZ // 6
            sel = (slice(step_z // 2, -2, step_z), slice(step_x // 2, None, step_x))
            speed = np.hypot(res.qx, res.qz)[sel]
            speed[speed == 0.0] = 1.0
            ax.quiver(X[sel], Z_plot[sel], res.qx[sel] / speed, res.qz[sel] / speed,
                      angles="xy", pivot="mid", color=FLOW_LINES, scale=40,
                      width=0.0025, headwidth=4, alpha=0.8)

        # Water table: thin white line on top of the colored aquifer
        ax.plot(x, wt, color=WATER_TABLE, lw=1.4, label="Water table", zorder=4)

        # Springs: where the computed Darcy flux points up out of the top
        for i, (i0, i1) in enumerate(spring_zones(res.spring_mask)):
            ax.plot(x[i0:i1 + 1], wt[i0:i1 + 1], color=SPRING, lw=6, alpha=0.9,
                    solid_capstyle="round", zorder=5,
                    label="Spring discharge zone" if i == 0 else None)
            i_peak = i0 + np.argmax(res.top_qz[i0:i1 + 1])  # strongest outflow
            ax.plot(x[i_peak], wt[i_peak], "o", ms=11, color=SPRING, mec=BACKGROUND,
                    mew=1.5, zorder=6)
            ax.annotate("spring", (x[i_peak], wt[i_peak]), xytext=(0, 14),
                        textcoords="offset points", ha="center", color=TEXT,
                        fontsize=10)

    ax.set_xlim(0.0, L)
    ax.set_ylim(bedrock_bottom, ground.max() + 0.1 * (ground.max() - bedrock_bottom))
    ax.set_xlabel("Distance along section x [m]", color=TEXT)
    ax.set_ylabel("Elevation z [m a.s.l.]", color=TEXT)
    ax.set_title(f"Cross-section, {scen.lower()} conditions", color=TEXT, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4,
              frameon=False, labelcolor=TEXT, fontsize=10)
    fig.tight_layout()
    return pn.pane.Matplotlib(fig, dpi=110, tight=True, sizing_mode="stretch_width")


def solver_status(D, K, b, A, scen, sev):
    """One line under the figure saying how the solver run went."""
    res = run_model(D, K, b, A, drought_fraction(scen, sev))
    if res is None:
        return "Solver not run: the water table is below the bedrock."
    state = "converged" if res.converged else "NOT converged"
    return (f"Solver: {NX} × {NZ} grid, {res.iterations} SOR iterations, {state}. "
            "Each column is stretched vertically so the aquifer top follows the water table.")


# ---------------------------------------------------------------------------
# Number cards
# ---------------------------------------------------------------------------
def discharge_per_day(res):
    """Spring discharge [m^3/day per m]; a dry aquifer (None) has none."""
    return 0.0 if res is None else res.spring_discharge_per_day


def total_discharge(D, K, b, A, scen, sev):
    return discharge_per_day(run_model(D, K, b, A, drought_fraction(scen, sev)))


def change_from_normal(D, K, b, A, scen, sev):
    normal = discharge_per_day(run_model(D, K, b, A, 0.0))
    now = discharge_per_day(run_model(D, K, b, A, drought_fraction(scen, sev)))
    if normal == 0.0:
        return 0.0
    return 100.0 * (now - normal) / normal


def flow_cell_count(D, K, b, A, scen, sev):
    res = run_model(D, K, b, A, drought_fraction(scen, sev))
    return 0 if res is None else res.n_flow_cells


inputs = dict(D=depth, K=conductivity, b=mean_elevation, A=amplitude,
              scen=scenario, sev=severity)


def number_card(title, func, fmt):
    return pn.indicators.Number(
        name=title,
        value=pn.bind(func, **inputs),
        format=fmt,
        default_color=TEXT,
        font_size="30pt",
        title_size="11pt",
        sizing_mode="stretch_width",
    )


cards = pn.Row(
    number_card("Total spring discharge [m³/day per m]", total_discharge, "{value:.1f}"),
    number_card("Change from normal [%]", change_from_normal, "{value:+.0f}"),
    number_card("Number of flow cells [-]", flow_cell_count, "{value:.0f}"),
    sizing_mode="stretch_width",
)

# ---------------------------------------------------------------------------
# "About the physics" tab
# ---------------------------------------------------------------------------
about = pn.pane.Markdown(
    """
### Governing equation

Steady groundwater flow in a vertical (x, z) cross-section. Hydraulic head h(x, z) [m] satisfies conservation of mass with Darcy's law:

    ∂/∂x (K ∂h/∂x) + ∂/∂z (K ∂h/∂z) = 0

For uniform hydraulic conductivity K [m/s] this is Laplace's equation:

    ∂²h/∂x² + ∂²h/∂z² = 0

Darcy flux (flow per unit area) is q = −K ∇h [m/s].

### Boundary conditions

- **Top (water table):** fixed head h(x, b) = b + A cos(nπx/L), where b is the mean water-table elevation [m], A the hill amplitude [m], n the number of half-wavelengths, and L the section length [m].
- **Bottom (impermeable bedrock, z = b − D):** no flow, ∂h/∂z = 0.
- **Left and right sides (groundwater divides):** no flow, ∂h/∂x = 0.

### Method

The section is covered by a regular grid. Each derivative is replaced by a centred finite difference, so every interior node's head becomes the average of its four neighbours. That system is solved with an iterative solver written for this project, sweeping the grid until the head stops changing. Flow vectors come from Darcy's law, and spring discharge is the upward flux through the top boundary where water leaves the ground.

### Drought scenario

Drought cuts recharge, so the water table under the hills drains down while in the valleys it stays pinned at the springs. With severity s (0 to 1) the amplitude becomes A(1 − s) and the mean water table drops by A·s. At 100 % the water table is flat at valley level and flow stops.

### Reading the figure

Colours are hydraulic head. White lines are flow paths (contours of the stream function); the same amount of water flows between each neighbouring pair. Springs are marked where the computed Darcy flux leaves the top boundary. The solver uses a rectangle whose top is the mean water table (Tóth's approximation); for display each column is stretched so the top follows the actual water table. The ground surface is taken to be the normal water table, so the tan unsaturated zone appears only under drought.
""",
    sizing_mode="stretch_width",
    max_width=850,
)

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
figure = pn.bind(plot_section, **inputs)
status = pn.pane.Markdown(pn.bind(solver_status, **inputs),
                          styles={"color": "#9a9a9a", "font-size": "12px"})

tabs = pn.Tabs(
    ("Cross-section", pn.Column(cards, figure, status, sizing_mode="stretch_width")),
    ("About the physics", about),
    sizing_mode="stretch_width",
)

pn.template.FastListTemplate(
    title="Mountain groundwater under drought",
    theme="dark",
    theme_toggle=False,
    accent_base_color=WATER,
    header_background="#1f3a52",
    sidebar=[
        "### Aquifer",
        depth, conductivity, mean_elevation, amplitude,
        "### Scenario",
        scenario, severity,
    ],
    main=[
        pn.pane.Markdown(
            "Steady 2D groundwater flow beneath a hilly water table, "
            "and how springs respond when drought lowers it.",
            styles={"font-size": "15px", "color": TEXT},
        ),
        tabs,
    ],
).servable()
