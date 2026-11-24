"""
Steady 2D groundwater flow in a vertical (x, z) cross-section (Toth problem).

Governing equation (conservation of mass + Darcy's law, uniform K):

    d2h/dx2 + d2h/dz2 = 0            (Laplace's equation)

    h  hydraulic head            [m]
    x  horizontal distance       [m]   (0 at the left side, L at the right)
    z  elevation                 [m]   (z_base at the bedrock, z_top at the water table)
    K  hydraulic conductivity    [m/s]

Boundary conditions:
    top    (z = z_top)  : fixed head h = water-table shape     (Dirichlet)
    bottom (z = z_base) : no flow, dh/dz = 0                  (Neumann)
    sides  (x = 0, L)   : no flow, dh/dx = 0 (groundwater divides)

Method: finite differences on a regular grid of nodes, solved with
red-black successive over-relaxation (SOR), an iterative method written
here by hand. Darcy flux q = -K grad(h) and spring discharge are computed
from the converged head.

Uses only numpy, so it runs in a script, a notebook, or the browser (Pyodide).
"""
from dataclasses import dataclass

import numpy as np

SECONDS_PER_DAY = 86400.0


def water_table_head(x, b, A, n, L, s=0.0):
    """Hydraulic head on the top boundary (the water table) [m].

    h(x) = b + s*x + A*cos(n*pi*x/L)

    x : horizontal position [m]
    b : mean water-table elevation [m]
    A : hill amplitude of the water table [m]
    n : number of half-wavelengths across the section [-]
    L : section length [m]
    s : regional slope [m/m]
    """
    return b + s * x + A * np.cos(n * np.pi * x / L)


def drought_water_table(b, A, severity):
    """Mean elevation [m] and amplitude [m] of the water table under drought.

    Drought cuts recharge. With less recharge the water table under the hills
    drains down, while in the valleys it stays pinned at the springs. So:
        valley head  b - A          stays fixed
        hill head    b + A    ->    falls toward the valley head
    severity 0 is normal conditions, severity 1 is a flat water table at
    valley level (no recharge, no flow).

    b        : normal mean water-table elevation [m]
    A        : normal hill amplitude [m]
    severity : drought severity, 0 to 1 [-]
    """
    A_now = A * (1.0 - severity)   # relief shrinks in proportion to recharge
    b_now = b - A * severity       # mean drops so the valley head b - A is unchanged
    return b_now, A_now


@dataclass
class Result:
    """Solver output. 2D arrays have shape (nz, nx): row 0 is the bottom."""

    x: np.ndarray                # node x positions [m], shape (nx,)
    z: np.ndarray                # node elevations [m], shape (nz,)
    head: np.ndarray             # hydraulic head h [m]
    qx: np.ndarray               # horizontal Darcy flux [m/s], + to the right
    qz: np.ndarray               # vertical Darcy flux [m/s], + upward
    stream_function: np.ndarray  # stream function psi [m^2/s]; contours are flow paths
    top_head: np.ndarray        # water-table head used on the top boundary [m]
    top_qz: np.ndarray           # vertical flux through the water table [m/s], + out
    spring_mask: np.ndarray      # True where water leaves the ground (qz > 0 at top)
    spring_discharge: float      # total outflow at the springs [m^2/s] (= m^3/s per m)
    recharge_inflow: float       # total inflow at the water table [m^2/s]
    n_flow_cells: int            # number of local flow cells [-]
    iterations: int              # SOR iterations used [-]
    residual_history: np.ndarray # relative residual after each iteration [-]
    converged: bool              # True if the residual dropped below tol
    omega: float                 # over-relaxation factor used [-]

    @property
    def spring_discharge_per_day(self):
        """Spring discharge in m^3/day per metre of section width."""
        return self.spring_discharge * SECONDS_PER_DAY


# ---------------------------------------------------------------------------
# The discrete Laplacian: the  d2h/dx2 + d2h/dz2  term of the PDE
# ---------------------------------------------------------------------------

def laplacian(h, dx, dz):
    """Finite-difference d2h/dx2 + d2h/dz2 at every node [1/m].

    Centred differences:
        d2h/dx2 ~ (h[i, j+1] - 2 h[i, j] + h[i, j-1]) / dx^2
        d2h/dz2 ~ (h[i+1, j] - 2 h[i, j] + h[i-1, j]) / dz^2

    The no-flow boundaries (bottom and both sides) use a ghost node outside
    the grid that mirrors the node just inside, so dh/dn = 0 there.
    np.pad(..., mode="reflect") builds exactly those mirrored ghost nodes.
    The top row is also padded, but its value is never used because the
    top head is fixed.
    """
    p = np.pad(h, 1, mode="reflect")
    center = p[1:-1, 1:-1]
    d2h_dx2 = (p[1:-1, 2:] - 2.0 * center + p[1:-1, :-2]) / dx**2
    d2h_dz2 = (p[2:, 1:-1] - 2.0 * center + p[:-2, 1:-1]) / dz**2
    return d2h_dx2 + d2h_dz2


def trapezoid(f, dx):
    """Trapezoid-rule integral of samples f spaced dx apart.

    Written out by hand because numpy renamed np.trapz to np.trapezoid,
    and the browser (Pyodide) may have either numpy version.
    """
    return np.sum(0.5 * (f[1:] + f[:-1])) * dx


def optimal_omega(nx, nz, dx, dz):
    """Over-relaxation factor that makes SOR converge fastest [-].

    Standard result for the Laplace equation on a rectangle: estimate how
    fast plain Jacobi iteration would shrink the error (rho), then
    omega = 2 / (1 + sqrt(1 - rho^2)). It is between 1 and 2.
    """
    wx, wz = 1.0 / dx**2, 1.0 / dz**2
    rho = (wx * np.cos(np.pi / nx) + wz * np.cos(np.pi / nz)) / (wx + wz)
    return 2.0 / (1.0 + np.sqrt(1.0 - rho**2))


# ---------------------------------------------------------------------------
# Main solver
# ---------------------------------------------------------------------------

def solve(L=2000.0, D=300.0, b=2800.0, A=40.0, n=4, K=1e-5,
          drought_severity=0.0, nx=101, nz=41,
          tol=1e-8, max_iter=20000, omega=None, initial_head=None):
    """Solve for steady head, Darcy flux, and spring discharge.

    Domain size
        L : section length [m]
        D : aquifer depth from the normal mean water table down to bedrock [m]
    Water table
        b : normal mean water-table elevation [m]
        A : normal hill amplitude [m]
        n : number of half-wavelengths across the section [-]
    Material
        K : hydraulic conductivity [m/s]
    Scenario
        drought_severity : 0 (normal) to 1 (no recharge) [-]
    Grid and iteration
        nx, nz   : number of nodes in x and z, boundaries included [-]
        tol      : stop when the residual falls to tol times its starting value [-]
        max_iter : give up after this many iterations [-]
        omega    : over-relaxation factor; None picks the optimal value [-]
        initial_head : starting guess for the head below the top row [m];
                       None uses the current mean water-table elevation
    """
    if not 0.0 <= drought_severity <= 1.0:
        raise ValueError("drought_severity must be between 0 and 1")

    # --- Water table and domain -------------------------------------------
    b_now, A_now = drought_water_table(b, A, drought_severity)
    z_base = b - D       # bedrock does not move during drought
    z_top = b_now        # top of the domain is the current mean water table
    if z_top <= z_base:
        raise ValueError("drought lowers the water table below the bedrock")

    # --- Grid ---------------------------------------------------------------
    x = np.linspace(0.0, L, nx)
    z = np.linspace(z_base, z_top, nz)
    dx = x[1] - x[0]
    dz = z[1] - z[0]

    # --- Top boundary condition (Dirichlet): head fixed at the water table ---
    top_head = water_table_head(x, b_now, A_now, n, L)

    # Initial guess: the mean water-table head everywhere (unless the caller
    # gives one), then the fixed top row.
    if initial_head is None:
        initial_head = b_now
    h = np.full((nz, nx), float(initial_head))
    h[-1, :] = top_head

    # --- Red-black ordering ------------------------------------------------
    # Colour the nodes like a chessboard. Every red node's four neighbours
    # are black and vice versa, so all red nodes can be updated at once with
    # numpy, then all black nodes. The top row is excluded: it is fixed.
    rows, cols = np.indices((nz, nx))
    red = ((rows + cols) % 2 == 0) & (rows < nz - 1)
    black = ((rows + cols) % 2 == 1) & (rows < nz - 1)
    unknown = rows < nz - 1

    if omega is None:
        omega = optimal_omega(nx, nz, dx, dz)

    # Dividing the Laplacian by this turns it into "neighbour average minus
    # the node's own value", i.e. the plain Gauss-Seidel correction.
    diag = 2.0 / dx**2 + 2.0 / dz**2

    # Starting residual, used to measure convergence as a ratio.
    r0 = np.max(np.abs(laplacian(h, dx, dz)[unknown]))
    residual_history = []
    converged = r0 == 0.0   # e.g. a flat water table is already the solution
    iterations = 0

    # --- SOR iteration --------------------------------------------------------
    while not converged and iterations < max_iter:
        for colour in (red, black):
            # Laplace's equation says the Laplacian should be zero. Move each
            # node toward the value that makes it zero, then go omega times
            # that far (omega > 1 overshoots on purpose to converge faster).
            correction = laplacian(h, dx, dz) / diag
            h[colour] += omega * correction[colour]
        iterations += 1

        # Convergence check: largest remaining error in the discrete PDE,
        # relative to where we started.
        r = np.max(np.abs(laplacian(h, dx, dz)[unknown])) / r0
        residual_history.append(r)
        converged = r < tol

    # --- Darcy flux:  q = -K grad(h)  ---------------------------------------
    # np.gradient uses centred differences inside the grid and second-order
    # one-sided differences on the edges.
    dh_dz, dh_dx = np.gradient(h, dz, dx, edge_order=2)
    qx = -K * dh_dx
    qz = -K * dh_dz

    # --- Stream function psi: flow paths ------------------------------------
    # For steady flow with no sources, the flux can be written as
    #     qx = d(psi)/dz,   qz = -d(psi)/dx,
    # which satisfies dqx/dx + dqz/dz = 0 automatically. Lines of constant
    # psi are flow paths, and the difference in psi between two lines is the
    # flow between them [m^2/s]. The bedrock is a flow path (no flow crosses
    # it), so psi = 0 there; integrate qx upward with the trapezoid rule.
    psi = np.zeros_like(h)
    for i in range(1, nz):
        psi[i] = psi[i - 1] + 0.5 * (qx[i] + qx[i - 1]) * dz

    # --- Spring discharge -----------------------------------------------------
    # Water leaves the aquifer where the flux through the water table points
    # up (qz > 0): those are the springs. Where it points down, recharge
    # enters. Integrate each along the top with the trapezoid rule.
    top_qz = qz[-1, :]
    spring_mask = top_qz > 0.0
    outflow = np.where(spring_mask, top_qz, 0.0)   # [m/s], springs only
    inflow = np.where(spring_mask, 0.0, -top_qz)   # [m/s], recharge only
    spring_discharge = trapezoid(outflow, dx)
    recharge_inflow = trapezoid(inflow, dx)

    # Each local flow cell runs from a recharge zone to a discharge zone, so
    # count the places where the top flux changes sign.
    signs = np.sign(top_qz[np.abs(top_qz) > 1e-12 * np.abs(top_qz).max(initial=0.0)])
    n_flow_cells = int(np.count_nonzero(np.diff(signs)))

    return Result(
        x=x, z=z, head=h, qx=qx, qz=qz, stream_function=psi,
        top_head=top_head, top_qz=top_qz, spring_mask=spring_mask,
        spring_discharge=float(spring_discharge),
        recharge_inflow=float(recharge_inflow),
        n_flow_cells=n_flow_cells,
        iterations=iterations,
        residual_history=np.array(residual_history),
        converged=bool(converged),
        omega=float(omega),
    )


if __name__ == "__main__":
    # Quick demo with the default parameters.
    for severity in (0.0, 0.5):
        res = solve(drought_severity=severity)
        print(f"drought {severity:.0%}: {res.iterations} iterations, "
              f"converged={res.converged}, "
              f"spring discharge {res.spring_discharge_per_day:.2f} m^3/day per m, "
              f"flow cells {res.n_flow_cells}")
