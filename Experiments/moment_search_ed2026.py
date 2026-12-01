import csv
import matplotlib.pyplot as plt
import numpy as np
from numpy import linalg as la
from scipy import optimize

import bfield

# --- Parse CSV ---
magnet_labels = ["18 Mag", "15 Mag", "12 Mag", "9 Mag", "6 Mag"]
magnet_lengths_mm = [40.84, 36.03, 31.22, 26.20, 21.32]
magnet_lengths_m = [l / 1000 for l in magnet_lengths_mm]
diameter_mm = 16.93
mradius = (diameter_mm / 2) / 1000  # m

positions_mm = np.array([0, 5, 10, 15, 20, 25, 30])  # mm, from magnet edge
positions_m = positions_mm / 1000  # m
n_points = len(positions_mm)

field_cols = [2, 5, 8, 11, 14]

raw_data = []
with open("Experiments/data_ed2026.csv", newline="") as f:
    reader = csv.reader(f)
    for row in reader:
        raw_data.append(row)

fields_mT = {}
for i, label in enumerate(magnet_labels):
    col = field_cols[i]
    values = []
    for row_idx in range(3, 3 + n_points):
        val_str = raw_data[row_idx][col].strip()
        if val_str:
            values.append(float(val_str))
    fields_mT[label] = np.array(values)

# --- Fit each magnet: moment only ---
results = {}

for i, label in enumerate(magnet_labels):
    mheight = magnet_lengths_m[i]
    half_height = mheight / 2
    experimental_mT = fields_mT[label]
    experimental_T = experimental_mT / 1000  # mT → T

    def objective(moment):
        moment = float(moment[0])
        ls = 0
        for j, z in enumerate(positions_m):
            # bfield measures from magnet center; experimental z is from edge
            pos = np.array([0.0, 0.0, z + half_height])
            b = bfield.solution(
                position=pos,
                mradius=mradius,
                mheight=mheight,
                moment=moment,
                accuracy=[40, 40],
            )
            ls += (experimental_T[j] - la.norm(b)) ** 2
        return ls

    initial_guess = [2.0]
    bounds = [(0.1, 50.0)]
    result = optimize.minimize(
        objective, initial_guess, bounds=bounds, method="L-BFGS-B"
    )

    fitted_moment = float(result.x[0])

    # --- Propagate 5% measurement uncertainty to the fitted moment ---
    # B is linearly proportional to moment: B_exp_i ≈ m * B_unit_i
    # where B_unit_i is the field per unit moment (moment = 1 A·m²).
    # With measurement uncertainty σ_i = 0.05 * B_exp_i:
    #   Var(m) = Σ(σ_i² * B_unit_i²) / [Σ(B_unit_i²)]²
    B_unit = np.zeros(n_points)
    for j, z in enumerate(positions_m):
        pos = np.array([0.0, 0.0, z + half_height])
        b = bfield.solution(
            position=pos,
            mradius=mradius,
            mheight=mheight,
            moment=1.0,
            accuracy=[40, 40],
        )
        B_unit[j] = la.norm(b)

    sigma_exp = 0.05 * experimental_T  # 5% absolute uncertainty
    var_m = np.sum(sigma_exp**2 * B_unit**2) / (np.sum(B_unit**2)) ** 2
    sigma_m = np.sqrt(var_m)

    results[label] = {
        "moment": fitted_moment,
        "sigma_m": sigma_m,
        "length_mm": magnet_lengths_mm[i],
        "mT": experimental_mT,
    }
    print(
        f"{label} ({magnet_lengths_mm[i]:.2f}mm): "
        f"moment = {fitted_moment:.4f} ± {sigma_m:.4f} A·m²"
    )

# --- Plot all 5 magnets ---
fig, axes = plt.subplots(2, 3, figsize=(14, 10))
axes = axes.flatten()

for i, label in enumerate(magnet_labels):
    ax = axes[i]
    r = results[label]
    mheight = magnet_lengths_m[i]
    half_height = mheight / 2

    ax.errorbar(
        positions_mm,
        r["mT"],
        yerr=0.05 * r["mT"],
        fmt="o",
        capsize=4,
        label="Experimental",
    )

    x_min = -magnet_lengths_mm[i] - 5
    x_max = 40
    dist_fine = np.linspace(x_min, x_max, 80)
    field_fine = np.array([])
    for z_mm in dist_fine:
        pos = np.array([0.0, 0.0, z_mm / 1000 + half_height])
        b = bfield.solution(
            position=pos,
            mradius=mradius,
            mheight=mheight,
            moment=r["moment"],
            accuracy=[40, 40],
        )
        field_fine = np.append(field_fine, la.norm(b) * 1000)

    # Theory band from propagated moment uncertainty
    nom = r["moment"]
    sig = r["sigma_m"]
    upper = field_fine * (nom + sig) / nom
    lower = field_fine * (nom - sig) / nom
    ax.fill_between(dist_fine, lower, upper, alpha=0.2, color="red")
    ax.plot(
        dist_fine,
        field_fine,
        "-",
        color="red",
        label=f"moment={nom:.3f}±{sig:.3f} A·m²",
    )
    ax.axvspan(-magnet_lengths_mm[i], 0, alpha=0.1, color="gray", label="Magnet")
    ax.set_xlabel("Distance from magnet edge (mm)")
    ax.set_ylabel("B-field (mT)")
    ax.set_title(f"{label} — L={magnet_lengths_mm[i]:.2f}mm")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)

axes[-1].set_visible(False)
plt.tight_layout()
plt.savefig("Experiments/moment_fit_ed2026.png", dpi=150)
plt.show()

# --- Summary table ---
print("\n--- Summary ---")
print(f"{'Magnet':<10} {'Length (mm)':<14} {'Moment (A·m²)':<24} {'Moment/Length (A·m²/m)'}")
print("-" * 75)
for label in magnet_labels:
    r = results[label]
    idx = magnet_labels.index(label)
    moment_per_m = r["moment"] / magnet_lengths_m[idx]
    sigma_per_m = r["sigma_m"] / magnet_lengths_m[idx]
    print(
        f"{label:<10} {r['length_mm']:<14.2f} "
        f"{r['moment']:.4f} ± {r['sigma_m']:.4f}   "
        f"{moment_per_m:.4f} ± {sigma_per_m:.4f}"
    )
