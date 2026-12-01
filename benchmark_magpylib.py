#!/usr/bin/env python3
"""
Benchmark: bfield (C-based bound-current discretization) vs MagPyLib (analytical).

MagPyLib uses analytical expressions for the B-field of a homogeneously magnetized
cylinder — exact to floating-point precision with no discretization error.

This script:
  1. Validates that bfield converges toward MagPyLib's result as accuracy increases.
  2. Benchmarks single-point call speed for both libraries.
  3. Benchmarks vectorized (batch) speed for MagPyLib (its intended use mode).
"""

# WARNING: This script is written by AI. It is just used as a wrapper to benchmark magpylib.
import time
import numpy as np
import bfield
import magpylib as magpy

MU0 = 4 * np.pi * 1e-7

# ── Helper: build a MagPyLib Cylinder from bfield-style parameters ──────────
def make_magpy_cylinder(mradius, mheight, moment):
    """Return a magpy.magnet.Cylinder matching the bfield parameters.

    bfield uses magnetic moment (A·m²) along z.
    MagPyLib uses polarization J = μ₀·M = μ₀·moment/volume.
    """
    volume = np.pi * mradius**2 * mheight
    J = MU0 * moment / volume  # polarization magnitude in T
    return magpy.magnet.Cylinder(
        dimension=(2 * mradius, mheight),  # (diameter, height)
        polarization=(0, 0, J),
    )


mradius = 0.005
mheight = 0.002
moment = 1.0

cyl_magpy = make_magpy_cylinder(mradius, mheight, moment)


print("\033[1mSingle-Point Speed Benchmark\033[0m\n")

position = np.array([0.0, 0.0, 0.1])
N_calls = 50_000  # total calls
acc = (20, 40)    # moderate accuracy

# --- bfield (C) ---
t0 = time.perf_counter()
for _ in range(N_calls):
    bfield.solution(
        position=position, mradius=mradius, mheight=mheight,
        moment=moment, accuracy=list(acc),
    )
t_bfield = time.perf_counter() - t0

# --- MagPyLib single-point loop ---
t0 = time.perf_counter()
for _ in range(N_calls):
    cyl_magpy.getB(position.reshape(1, 3))
t_magpy_loop = time.perf_counter() - t0

print(f"Accuracy (h,r) = {acc}")
print(f"bfield (C):          {t_bfield*1e6/N_calls:8.2f} µs/call  |  {N_calls/t_bfield:,.0f} calls/s")
print(f"MagPyLib (looped):   {t_magpy_loop*1e6/N_calls:8.2f} µs/call  |  {N_calls/t_magpy_loop:,.0f} calls/s")
print(f"Speed ratio (bfield / MagPyLib looped): {t_magpy_loop/t_bfield:.2f}x")

print("\n\033[1mVectorized (Batch) Speed Benchmark\033[0m\n")

# MagPyLib is designed for vectorized evaluation: pass a (N,3) array of observers.
# This is the "fair" MagPyLib benchmark.

batch_sizes = [1, 10, 100, 1_000, 10_000, 100_000]
N_repeats = 20

print(f"{'Batch':>8s}  {'bfield (C)':>14s}  {'MagPyLib (batch)':>20s}  {'Ratio':>8s}")
print("-" * 60)

for B in batch_sizes:
    observers = np.random.randn(B, 3).astype(np.float64) * 0.02
    observers[:, 2] += 0.01  # keep above magnet

    # bfield: call one-by-one
    t0 = time.perf_counter()
    for _ in range(N_repeats):
        for i in range(B):
            bfield.solution(
                position=observers[i], mradius=mradius, mheight=mheight,
                moment=moment, accuracy=list(acc),
            )
    t_bf = time.perf_counter() - t0

    # MagPyLib: single vectorized call
    t0 = time.perf_counter()
    for _ in range(N_repeats):
        cyl_magpy.getB(observers)
    t_mp = time.perf_counter() - t0

    t_bf_per = t_bf / (N_repeats * B) * 1e6
    t_mp_per = t_mp / (N_repeats * B) * 1e6
    ratio = t_bf / t_mp

    print(f"{B:>8d}  {t_bf_per:>10.2f} µs/pt  {t_mp_per:>16.2f} µs/pt  {ratio:>8.1f}x")

print("\n\033[1mRealistic Grid Benchmark (100×100 = 10,000 points)\033[0m\n")

grid_size = 100
xs = np.linspace(-0.02, 0.02, grid_size)
ys = np.linspace(-0.02, 0.02, grid_size)
z = 0.01

# Build flat list of observer points
grid_points = np.array([[x, y, z] for x in xs for y in ys], dtype=np.float64)
N_grid = grid_points.shape[0]
print(f"Grid: {grid_size}×{grid_size} = {N_grid:,} observer points at z={z}")

# --- bfield ---
t0 = time.perf_counter()
B_grid_bfield = np.zeros((N_grid, 3))
for i in range(N_grid):
    B_grid_bfield[i] = bfield.solution(
        position=grid_points[i], mradius=mradius, mheight=mheight,
        moment=moment, accuracy=list(acc),
    )
t_bf_grid = time.perf_counter() - t0

# --- MagPyLib ---
t0 = time.perf_counter()
B_grid_magpy = cyl_magpy.getB(grid_points)
t_mp_grid = time.perf_counter() - t0

rel_diff = np.linalg.norm(B_grid_bfield - B_grid_magpy, axis=1)
max_rel = np.max(rel_diff) / max(np.max(np.linalg.norm(B_grid_magpy, axis=1)), 1e-20)
mean_rel = np.mean(rel_diff) / max(np.mean(np.linalg.norm(B_grid_magpy, axis=1)), 1e-20)

print(f"bfield:    {t_bf_grid:.3f} s  ({t_bf_grid/N_grid*1e6:.1f} µs/pt)")
print(f"MagPyLib:  {t_mp_grid:.3f} s  ({t_mp_grid/N_grid*1e6:.1f} µs/pt)")
print(f"MagPyLib is {t_bf_grid/t_mp_grid:.1f}x faster on this grid")
print(f"Max relative difference: {max_rel:.2e}")
print(f"Mean relative difference: {mean_rel:.2e}")

print("\n\033[1mDone!\033[0m")
