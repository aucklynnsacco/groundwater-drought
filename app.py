"""Panel interface. Only imports and calls model/solver.py.

The solver does not exist yet, so the figure and number cards show
PLACEHOLDER values built from model.solver.water_table_head(). Everything in
the "PLACEHOLDER" section below gets replaced by solver calls later.
"""
import numpy as np
import panel as pn
from matplotlib.figure import Figure

from model.solver import water_table_head

pn.extension()

# ---------------------------------------------------------------------------
# Fixed settings
# ---------------------------------------------------------------------------
L = 2000.0    # section length [m]
N_HALF = 4    # number of half-wavelengths of the water table [-]
SECONDS_PER_DAY = 86400.0

# Colors for the dark theme and the geology-style figure
BACKGROUND = "#181818"   # figure background, close to the template's
TEXT = "#d9d9d9"
UNSATURATED = "#c8a46e"  # dry sediment above the water table (tan)
SATURATED = "#7a5c3a"    # wet sediment below the water table (dark brown)
BEDROCK = "#4a4a4a"      # impermeable base (grey)
GROUND_LINE = "#6b8f3a"  # vegetated ground surface (green)
WATER = "#3fa9f5"        # water table and springs (blue)

# ---------------------------------------------------------------------------
# Sidebar widgets (every slider name carries its unit)
# ---------------------------------------------------------------------------
depth = pn.widgets.FloatSlider(
    name="Aquifer depth below mean water table D [m]",
    start=50.0, end=1000.0, step=10.0, value=300.0,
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

# Locator map, made by scripts/make_locator_map.py. scripts/build_site.sh
# copies assets/ into the site, and the browser loads it from there.
locator_map = pn.pane.HTML(
    '<img src="assets/locator_map.svg" alt="Colorado locator map" style="width:100%">',
    sizing_mode="stretch_width",
)


# ---------------------------------------------------------------------------
# PLACEHOLDER: fake scenario until model/solver.py has a real solver.
# The ground surface is a taller copy of the water-table shape, and drought
# simply lowers and flattens the water table. None of this is physics.
# ---------------------------------------------------------------------------
def placeholder_section(D, K, b, A, scen, sev):
    """Return x, ground surface, water table, and base elevations [m]."""
    x = np.linspace(0.0, L, 401)
    ground = b + 10.0 + 1.5 * A * np.cos(N_HALF * np.pi * x / L)

    s = sev / 100.0 if scen == "Drought" else 0.0
    b_now = b - 0.6 * A * s          # drought lowers the water table...
    A_now = A * (1.0 - 0.3 * s)      # ...and flattens it
    water_table = water_table_head(x, b_now, A_now, N_HALF, L)

    # The water table cannot rise above the ground: where it would, water
    # leaves the ground as a spring.
    water_table = np.minimum(water_table, ground)
    base = b - D
    return x, ground, water_table, base


def spring_locations(x, ground, water_table):
    """Center x [m] of each stretch where the water table meets the ground."""
    wet = water_table >= ground - 1e-9
    springs = []
    start = None
    for i, w in enumerate(wet):
        if w and start is None:
            start = i
        if start is not None and (not w or i == len(wet) - 1):
            end = i if w else i - 1
            springs.append(0.5 * (x[start] + x[end]))
            start = None
    return springs


def placeholder_discharge(D, K, b, A, scen, sev):
    """Rough Darcy-style discharge [m^3/day per m] (PLACEHOLDER, not the model)."""
    x, ground, wt, base = placeholder_section(D, K, b, A, scen, sev)
    n_springs = len(spring_locations(x, ground, wt))
    gradient = (wt.max() - wt.min()) / (L / N_HALF)  # [m/m]
    per_spring = K * gradient * D * SECONDS_PER_DAY   # [m^3/day per m]
    return n_springs * per_spring


# ---------------------------------------------------------------------------
# Figure: geology-style cross-section
# ---------------------------------------------------------------------------
def plot_section(D, K, b, A, scen, sev):
    x, ground, wt, base = placeholder_section(D, K, b, A, scen, sev)
    bedrock_bottom = base - 0.15 * D

    fig = Figure(figsize=(11, 5.5), facecolor=BACKGROUND)
    ax = fig.subplots()
    ax.set_facecolor(BACKGROUND)

    # Layers, from the bottom up
    ax.fill_between(x, bedrock_bottom, base, color=BEDROCK, hatch="//",
                    edgecolor="#5e5e5e", lw=0, label="Impermeable bedrock")
    ax.fill_between(x, base, wt, color=SATURATED, label="Saturated aquifer")
    ax.fill_between(x, wt, ground, color=UNSATURATED, label="Unsaturated zone")

    # Ground surface and water table
    ax.plot(x, ground, color=GROUND_LINE, lw=2.5, label="Ground surface")
    ax.plot(x, wt, color=WATER, lw=2.5, label="Water table")

    # Springs where the water table meets the ground
    springs = spring_locations(x, ground, wt)
    for i, xs in enumerate(springs):
        zs = np.interp(xs, x, ground)
        ax.plot(xs, zs, "o", ms=11, color=WATER, mec="white", mew=1.5,
                label="Spring" if i == 0 else None)
        ax.annotate("spring", (xs, zs), xytext=(0, 14), textcoords="offset points",
                    ha="center", color=TEXT, fontsize=10)

    # Water-table symbol (inverted triangle) on the highest point in the
    # middle half of the section, so it is not cut off at the edges
    quarter = len(x) // 4
    i_top = quarter + np.argmax(wt[quarter:3 * quarter])
    ax.plot(x[i_top], wt[i_top] + 0.03 * D, "v", ms=10, color=WATER)

    ax.text(0.99, 0.02, "PLACEHOLDER: not a model result", transform=ax.transAxes,
            ha="right", va="bottom", color="#ff9f43", fontsize=10, fontweight="bold")

    ax.set_xlim(0.0, L)
    ax.set_ylim(bedrock_bottom, ground.max() + 0.1 * (ground.max() - bedrock_bottom))
    ax.set_xlabel("Distance along section x [m]", color=TEXT)
    ax.set_ylabel("Elevation z [m a.s.l.]", color=TEXT)
    ax.set_title(f"Cross-section, {scen.lower()} conditions", color=TEXT, loc="left")
    ax.tick_params(colors=TEXT)
    for spine in ax.spines.values():
        spine.set_color("#555555")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False,
              labelcolor=TEXT, fontsize=10)
    fig.tight_layout()
    return pn.pane.Matplotlib(fig, dpi=110, tight=True, sizing_mode="stretch_width")


# ---------------------------------------------------------------------------
# Number cards (PLACEHOLDER values)
# ---------------------------------------------------------------------------
def total_discharge(D, K, b, A, scen, sev):
    return placeholder_discharge(D, K, b, A, scen, sev)


def change_from_normal(D, K, b, A, scen, sev):
    normal = placeholder_discharge(D, K, b, A, "Normal", sev)
    now = placeholder_discharge(D, K, b, A, scen, sev)
    if normal == 0.0:
        return 0.0
    return 100.0 * (now - normal) / normal


def flow_cell_count(D, K, b, A, scen, sev):
    # In a Toth-type section each half-wavelength holds one local flow cell.
    return N_HALF


inputs = dict(D=depth, K=conductivity, b=mean_elevation, A=amplitude,
              scen=scenario, sev=severity)


def number_card(title, func, fmt):
    return pn.indicators.Number(
        name=f"{title} (placeholder)",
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

Drought is represented by a lower and flatter water table, which reduces the head differences that drive flow to the springs.
""",
    sizing_mode="stretch_width",
    max_width=850,
)

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
figure = pn.bind(plot_section, **inputs)

tabs = pn.Tabs(
    ("Cross-section", pn.Column(cards, figure, sizing_mode="stretch_width")),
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
        "### Location",
        locator_map,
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
