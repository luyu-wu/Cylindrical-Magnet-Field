#!/usr/bin/env python

"""
This solution uses a bound current line integral approximation, numerically integrated along the length of the cylinder to obtain a valid approximation of the B-field of the cylindrical ferromagnets at any point outside it.
"""

## MODULES
import numpy as np
from numba import njit

# X AND Y ARE PLANAR DIRECTIONS, Z IS VERTICAL

@njit(cache=True)
def solution(
    position=np.array([0.0, 0.0, 1.0]),
    mradius=0.005,
    mheight=0.003,
    moment=1.0,
    accuracy=[10, 16],
):
    field = np.zeros(3)
    n_z   = accuracy[0]
    n_phi = accuracy[1]
    dz    = mheight / n_z
    dphi  = 2 * np.pi / n_phi
    if mheight == 0:
        heights = np.zeros(1)
        I_slice = moment / (np.pi * mradius**2)
    else:
        n_z     = accuracy[0]
        dz      = mheight / n_z
        K       = moment / (np.pi * mradius**2 * mheight)
        I_slice = K * dz
        heights = np.linspace(-mheight / 2 + dz / 2, mheight / 2 - dz / 2, n_z)

    for h in heights:
        for p in range(n_phi):
            phi1 = p * dphi
            phi2 = (p + 1) * dphi
            v1 = np.array([np.cos(phi1) * mradius, np.sin(phi1) * mradius, h])
            v2 = np.array([np.cos(phi2) * mradius, np.sin(phi2) * mradius, h])
            dl = v2 - v1
            r  = position - (v1 + v2) / 2
            field += np.cross(dl, r) / (np.linalg.norm(r) ** 3)

    return field * (1e-7 * I_slice)
