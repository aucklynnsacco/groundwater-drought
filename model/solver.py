"""
Steady 2D groundwater flow in a vertical (x, z) cross-section.

The solver is not written yet. For now this module holds only the water-table
(top boundary) head, so the app can be tested with a separate module.

Uses only numpy, so it runs in a script, a notebook, or the browser (Pyodide).
"""
import numpy as np


def water_table_head(x, b, A, n, L, s=0.0):
    """Hydraulic head on the top boundary z = b (the water table) [m].

    h(x, b) = b + s*x + A*cos(n*pi*x/L)

    x : horizontal position [m]
    b : mean water-table height above the impermeable base [m]
    A : hill amplitude of the water table [m]
    n : number of half-wavelengths across the section [-]
    L : section length [m]
    s : regional slope [m/m]
    """
    return b + s * x + A * np.cos(n * np.pi * x / L)
