"""Draw a simple Colorado locator map for the app sidebar.

Writes assets/locator_map.svg. Run from the repo root:

    .venv/bin/python scripts/make_locator_map.py

No downloaded map data is used: Colorado's border is (almost) a rectangle
of latitude and longitude lines, so it is drawn from its corner coordinates.
Re-run this script after changing the cross-section location below.
"""
import numpy as np
from matplotlib.figure import Figure

# Colorado border, in degrees [deg]
WEST, EAST = -109.05, -102.04   # longitude
SOUTH, NORTH = 37.0, 41.0       # latitude

# Reference city: Denver [deg]
DENVER = (-104.99, 39.74)

# Cross-section location [deg]. PLACEHOLDER: set this to the real study site.
# The real section is ~2 km long, too short to see at state scale, so the
# line is drawn longer than true length.
SECTION_START = (-105.80, 39.65)
SECTION_END = (-105.45, 39.65)

# Colors chosen to read on the app's dark sidebar
OUTLINE = "#d9d9d9"
LAND = "#2b2b2b"
SECTION = "#3fa9f5"
TEXT = "#d9d9d9"

fig = Figure(figsize=(3.2, 2.5))
ax = fig.subplots()

# State outline: a closed rectangle of the four border lines
lon = [WEST, EAST, EAST, WEST, WEST]
lat = [SOUTH, SOUTH, NORTH, NORTH, SOUTH]
ax.fill(lon, lat, color=LAND)
ax.plot(lon, lat, color=OUTLINE, lw=1.2)
ax.text((WEST + EAST) / 2, NORTH - 0.35, "COLORADO", color=TEXT,
        ha="center", va="top", fontsize=9, fontweight="bold")

# Denver, for orientation
ax.plot(*DENVER, "o", color=TEXT, ms=3)
ax.text(DENVER[0] + 0.15, DENVER[1], "Denver", color=TEXT, fontsize=7, va="center")

# Cross-section line
ax.plot([SECTION_START[0], SECTION_END[0]], [SECTION_START[1], SECTION_END[1]],
        color=SECTION, lw=3, solid_capstyle="round")
ax.text(SECTION_START[0], SECTION_START[1] - 0.2, "cross-section\n(not to scale)",
        color=SECTION, fontsize=7, ha="center", va="top")

# Make one degree of longitude the right width at Colorado's latitude
ax.set_aspect(1 / np.cos(np.radians((SOUTH + NORTH) / 2)))
ax.set_xlim(WEST - 0.3, EAST + 0.3)
ax.set_ylim(SOUTH - 0.3, NORTH + 0.3)
ax.axis("off")

fig.patch.set_alpha(0.0)  # transparent background
fig.tight_layout(pad=0.1)
# Date=None keeps the file identical between runs, so git sees no change.
fig.savefig("assets/locator_map.svg", metadata={"Date": None})
print("Wrote assets/locator_map.svg")
