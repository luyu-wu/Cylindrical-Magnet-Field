#!/usr/bin/python
## MODULES
import numpy as np
import matplotlib.pyplot as plt
from numpy import linalg as la
import bfield

a = 0.01          # radius  (m)
b = 0.001           # length  (m)
m = 1         # magnetic moment magnitude (A·m²)
v_steps   = 2
cir_steps = 24

z_all  = np.linspace(0.001, 0.3, 100)   # above  the magnet

# ── Dipole model ──────────────────────────────────────────────────────────────
def dipole_Bz(z_val):
    position = np.array([0.0, 0.0, z_val])
    r = la.norm(position)
    position_unit = position / r
    mu_hat = np.array([0.0, 0.0, 1.0])
    xd = (1e-7 / r**3) * (
        3 * position_unit * np.dot(mu_hat, position_unit) - mu_hat
    )
    return xd[2]

Bz_dipole = np.array([dipole_Bz(z) for z in z_all])

# ── Biot-Savart (current cylinder) model ──────────────────────────────────────
Bz_bs = np.zeros_like(z_all)
for idx, z_val in enumerate(z_all):
    xd = bfield.solution(
        np.array([0.0, 0.0, z_val]),
        mradius=a,
        mheight=b,
        accuracy=[v_steps, cir_steps],
        moment=m,
    )
    Bz_bs[idx] = xd[2]

fig, ax = plt.subplots()

ax.plot(z_all * 100, np.abs(Bz_bs),     label="Biot-Savart (cylinder)", color="#1f77b4", lw=2)
ax.plot(z_all * 100, np.abs(Bz_dipole), label="Dipole approximation",   color="#ff7f0e", lw=2, linestyle="--")

ax.set_yscale("log")
ax.set_ylabel("|Bz|  (T)")
ax.set_xlabel("Pos  (m)")

ax.set_title("On-axis Bz: dipole model vs. Biot-Savart current cylinder")
ax.legend()
ax.grid(True, which="both", linestyle=":", alpha=0.5)


plt.tight_layout()
plt.show()
