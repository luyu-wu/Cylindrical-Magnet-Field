#!/usr/bin/python

## MODULES
from time import perf_counter
import smplotlib
import matplotlib.pyplot as plt
import numpy as np
from tqdm import tqdm

import bfield

v_steps = 20  # circles around the magnet
cir_steps = 100  # steps around the circle

a = 0.16  # radius of the magnet in meters
b = 0.02  # length of the magnet in meters
N = 130
I = 1.0
m = N * I * np.pi * a**2

magnet_pos = np.array([[0, -0.08], [0, 0.08]])
magnet_ori = np.array([1, 1])
grid = 500
grid_size = 0.5
x = np.linspace(-grid_size / 2, grid_size / 2, grid)
z = np.linspace(-grid_size / 2, grid_size / 2, grid)

X, Z = np.meshgrid(x, z)

Bx, Bz = np.meshgrid(np.zeros(grid), np.zeros(grid))

print("Solving Biot-Savart Array")
t1_start = perf_counter()

for mag_num, mpos in enumerate(magnet_pos):
    for i in tqdm(range(grid)):
        for y in range(grid):
            xd = magnet_ori[mag_num] * bfield.solution(
                np.array([x[i] - mpos[0], 0, z[y] - mpos[1]]),
                moment=m,
                mradius=a,
                mheight=b,
                accuracy=[v_steps, cir_steps],
            )
            Bx[y, i] += xd[0]
            Bz[y, i] += xd[2]

t1_stop = perf_counter()

print("Elapsed time:", (t1_stop - t1_start), "s")

B_mag = np.log10(np.sqrt(Bx**2 + Bz**2))

fig, ax = plt.subplots(figsize=(8, 8))

bg = ax.pcolormesh(
    X,
    Z,
    B_mag,
    cmap="inferno",
    shading="auto",
    alpha=0.75,
    zorder=0,
)

# Plot the B-field streamlines on top
print("Rendering Stream Plot")
stream = ax.streamplot(
    X,
    Z,
    Bx,
    Bz,
    density=1.5,
    color="black",
    linewidth=1,
    arrowsize=0.8,
    broken_streamlines=True,
    zorder=1,
)

# Plot the magnet
for magnet_p in magnet_pos:
    ax.add_patch(
        plt.Rectangle(
            (magnet_p[0] - a, magnet_p[1] - b / 2),
            2 * a,
            b,
            fill=True,
            facecolor="grey",
            edgecolor="black",
            zorder=2,
        )
    )

# Add colorbars
cbar_bg = fig.colorbar(bg, ax=ax, fraction=0.046, pad=0.1)
cbar_bg.set_label("Log Magnetic Field / Current (T/A)")


ax.set_xlabel("x / m")
ax.set_ylabel("z / m")
ax.set_aspect("equal")
ax.set_xlim(-grid_size / 2, grid_size / 2)
ax.set_ylim(-grid_size / 2, grid_size / 2)

plt.tight_layout()


z0_idx = grid // 2
fig2, ax2 = plt.subplots(figsize=(6, 6))
ax2.plot(x, Bz[z0_idx, :]/0.00073055)
ax2.set_xlabel("x / m")
ax2.set_ylabel("Numerical Field / Analytical Field")
ax2.grid(alpha=0.3)
ax2.set_xlim(-0.1,0.1)
ax2.set_ylim(0.9,1.02)
plt.tight_layout()
plt.show()
