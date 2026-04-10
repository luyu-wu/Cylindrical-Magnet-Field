#!/usr/bin/python
## MODULES
import numpy as np
import matplotlib.pyplot as plt
from numpy import linalg as la
import bfield
import lorentz

a = 0.01        # radius  (m)
b = 0.001       # length  (m)
m = 1           # magnetic moment magnitude (A·m²)

v_steps   = 1
cir_steps = 24

z_all = np.linspace(0.001, 1, 100)

def dipole_Fz(z_val):
    mu0 = 4 * np.pi * 1e-7
    return (3 * mu0 / (2 * np.pi)) * (m ** 2) / (z_val ** 4)

Fz_dipole = np.array([dipole_Fz(z) for z in z_all])

Fz_bs = np.zeros_like(z_all)

for idx, z_val in enumerate(z_all):
    position = np.array([0.0, 0.0, z_val])

    # Use z-oriented probe magnet (aligned with source)
    orientation = np.array([0.0, 0.0, 1.0])

    xd = lorentz.solution(
        position,
        moment=m,
        mradius=a,
        mheight=b,
        accuracy=[v_steps, cir_steps],
        orientation=orientation,
    )
    Fz_bs[idx] = xd[2]

# ── Plot ───────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots()

ax.plot(z_all * 100, np.abs(Fz_bs),     label="Biot-Savart / Lorentz (cylinder)", color="#1f77b4", lw=2)
ax.plot(z_all * 100, np.abs(Fz_dipole), label="Dipole-dipole approximation",      color="#ff7f0e", lw=2, linestyle="--")

ax.set_yscale("log")
ax.set_ylabel("|Fz|  (N)")
ax.set_xlabel("z  (cm)")
ax.set_title("On-axis Fz: dipole-dipole model vs. Biot-Savart / Lorentz cylinder")
ax.legend()
ax.grid(True, which="both", linestyle=":", alpha=0.5)
plt.tight_layout()
plt.show()
