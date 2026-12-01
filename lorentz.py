#!/usr/bin/env python


import ctypes
import os

import numpy as np
_lib = ctypes.CDLL(os.path.abspath("./liblorentz.so"))

_lib.lorentz_force.argtypes = [
    ctypes.POINTER(ctypes.c_double),  # position[3]
    ctypes.c_double,  # r_coil
    ctypes.c_double,  # h_coil
    ctypes.c_int,     # N
    ctypes.c_double,  # current
    ctypes.c_double,  # mheight
    ctypes.c_double,  # moment
    ctypes.c_double,  # mradius
    ctypes.c_int,     # h_acc
    ctypes.c_int,     # r_acc
    ctypes.POINTER(ctypes.c_double),  # out[3]
]
_lib.lorentz_force.restype = None


def solution(
    position=np.array([0.0, 0.0, 1.0]),
    r_coil=0.005,
    h_coil=0.0,
    N=1,
    current=1.0,
    mheight=0.003,
    moment=1.0,
    mradius=None,
    accuracy=(20, 20),
):
    position = np.asarray(position, dtype=np.float64)

    h_acc, r_acc = int(accuracy[0]), int(accuracy[1])

    out = np.zeros(3, dtype=np.float64)

    _lib.lorentz_force(
        position.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        float(r_coil),
        float(h_coil),
        int(N),
        float(current),
        float(mheight),
        float(moment),
        float(mradius),
        h_acc,
        r_acc,
        out.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
    )
    return out
