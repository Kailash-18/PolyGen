"""Quadric Error Metrics (QEM) matrix math helpers."""
import math
from typing import Tuple

Vec3 = Tuple[float, float, float]

def compute_face_normal(v0: Vec3, v1: Vec3, v2: Vec3) -> Vec3:
    ax, ay, az = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    bx, by, bz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = ay * bz - az * by
    ny = az * bx - ax * bz
    nz = ax * by - ay * bx
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1e-12
    return (nx / length, ny / length, nz / length)

def plane_quadric(v0: Vec3, normal: Vec3) -> Tuple[float, float, float, float]:
    d = -(normal[0] * v0[0] + normal[1] * v0[1] + normal[2] * v0[2])
    return (normal[0], normal[1], normal[2], d)
