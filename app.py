"""Panel interface. Only imports and calls model/solver.py."""
import numpy as np
import panel as pn
from matplotlib.figure import Figure

from model.solver import water_table_head

pn.extension()

# Fixed values for this minimal test app
L = 2000.0  # section length [m]
b = 300.0   # mean water-table height [m]
n = 2       # number of half-wavelengths [-]

amplitude = pn.widgets.FloatSlider(
    name="Hill amplitude A [m]", start=0.0, end=100.0, step=1.0, value=15.0
)


def plot_water_table(A):
    """Draw the water-table head h(x, b) for the slider value A [m]."""
    x = np.linspace(0.0, L, 201)
    h = water_table_head(x, b, A, n, L)

    # Figure (not pyplot) so old figures are not kept in memory
    fig = Figure(figsize=(7, 3.5))
    ax = fig.subplots()
    ax.plot(x, h)
    ax.set_xlabel("Horizontal distance x [m]")
    ax.set_ylabel("Water-table head h [m]")
    ax.set_ylim(b - 110.0, b + 110.0)
    ax.set_title("Water table (test app)")
    fig.tight_layout()
    return pn.pane.Matplotlib(fig, dpi=100, tight=True)


pn.Column(
    "# Groundwater cross-section (deployment test)",
    amplitude,
    pn.bind(plot_water_table, amplitude),
).servable(title="Groundwater flow")
